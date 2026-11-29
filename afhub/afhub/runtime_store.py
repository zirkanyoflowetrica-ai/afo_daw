"""Adapta contratos de paquetes existentes a nombres reales de runtimes Python/Qt."""
import ctypes,hashlib,json,os,re,shutil,sys,tempfile
from contextlib import contextmanager
from pathlib import Path,PurePosixPath
from af_hub.packages import PackageStore,token

def safe_path(root,name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name or '\0' in name:raise ValueError('Ruta de paquete inválida')
    parts=name.split('/')
    for part in parts:
        if part in ('','.','..') or len(part)>255 or part.endswith(('.',' ')) or any(c in part for c in '<>"|?*') or any(ord(c)<32 for c in part):raise ValueError('Nombre de archivo inválido')
        if part.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:raise ValueError('Nombre reservado')
    if PurePosixPath(name).is_absolute():raise ValueError('Ruta absoluta no admitida')
    target=Path(root).joinpath(*parts)
    if not target.resolve().is_relative_to(Path(root).resolve()):raise ValueError('La ruta sale del paquete')
    walk=Path(root)
    for part in parts:
        walk=walk/part
        if walk.is_symlink() or (hasattr(walk,'is_junction') and walk.is_junction()):raise ValueError('No se admiten enlaces')
    return target

def alive(pid):
    """¿Sigue abierto ese proceso? (os.kill no sirve para preguntarlo en Windows)"""
    if sys.platform!='win32':
        try:os.kill(pid,0);return True
        except ProcessLookupError:return False
        except PermissionError:return True
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.restype=ctypes.c_void_p;kernel.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32]
    kernel.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)];kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=kernel.OpenProcess(0x1000,0,pid)
    if not handle:return ctypes.get_last_error()==5       # acceso denegado: existe
    code=ctypes.c_uint32()
    try:return bool(kernel.GetExitCodeProcess(handle,ctypes.byref(code))) and code.value==259
    finally:kernel.CloseHandle(handle)

class RuntimeStore(PackageStore):
    @contextmanager
    def locked(self):
        """Como el original, pero un cierre a mitad de instalación no bloquea el Hub para siempre."""
        lock=self.root/'.operation.lock'
        try:pid=int(lock.read_text() or 0)
        except (OSError,ValueError):pid=0
        if pid and not alive(pid):
            lock.unlink(missing_ok=True)
        try:
            with super().locked():yield
        except FileExistsError:
            raise ValueError('Otra instalación está en curso') from None
    def install(self,source,archive=''):
        source=Path(source).resolve();manifest=json.loads((source/'package.json').read_text('utf-8'))
        if manifest.get('schema')!=1:raise ValueError('Esquema inválido')
        package,version=token(manifest['id']),token(manifest['version']);files=manifest['files']
        if not isinstance(files,dict) or not files:raise ValueError('Paquete vacío')
        seen=set()
        for name,expected in files.items():
            safe_path(source,name)
            if name.casefold() in seen or not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected):raise ValueError('Manifiesto inválido')
            seen.add(name.casefold())
        with self.locked():
            stage=Path(tempfile.mkdtemp(prefix='staging-',dir=self.root))
            try:
                for name,expected in files.items():
                    src,dst=safe_path(source,name),safe_path(stage,name)
                    if not src.is_file():raise ValueError('Archivo ausente: '+name)
                    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
                    with dst.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
                    if actual!=expected:raise ValueError('Archivo dañado: '+name)
                relative=f'{package}-{version}-{stage.name}';destination=self.root/relative;stage.rename(destination)
                registry=self.registry();previous=registry.get(package,{}).get('active');registry[package]=dict(version=version,active=relative,previous=previous,files=files,archive=archive);self._save(registry)
                return destination
            finally:
                if stage.exists() and stage.parent==self.root and stage.name.startswith('staging-'):shutil.rmtree(stage)
    def verify(self,package):
        entry=self.registry()[token(package)];root=safe_path(self.root,entry['active']);bad=[]
        for name,expected in entry['files'].items():
            path=safe_path(root,name)
            if not path.is_file():bad.append(name);continue
            with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            if actual!=expected:bad.append(name)
        return bad
