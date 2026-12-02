"""Biblioteca offline sobre el PackageStore existente de AFO."""
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from .runtime_store import RuntimeStore,alive,safe_path

def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def ecosystem_root():
    if os.environ.get('AF_ROOT'):return Path(os.environ['AF_ROOT']).resolve()
    if getattr(sys,'frozen',False):return Path(sys.executable).resolve().parents[2]
    return Path(__file__).resolve().parents[2]

AFO_APPID='{6F1C2A57-3E8B-4C1D-9A2F-AF0A11F0E001}_is1'   # installer/AllForOne.iss

def registered_afo():
    """Carpeta donde el instalador de AllForOne dejó el programa (Windows la apunta al instalar)."""
    if os.name!='nt':return None
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive,'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\'+AFO_APPID) as k:
                return Path(winreg.QueryValueEx(k,'InstallLocation')[0])
        except OSError:continue
    return None

def hub_data():return Path(os.environ.get('AFHUB_DATA',str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'AFHub')))

class Library:
    def __init__(self,root=None,data=None):
        self.root=Path(root or ecosystem_root()).resolve();self.data=Path(data or hub_data()).resolve();self.data.mkdir(parents=True,exist_ok=True)
        self.store=RuntimeStore(self.data/'Apps')
        catalog=self.root/'HubCatalog/catalog.json'    # en una copia de trabajo aún sin empaquetar no existe: biblioteca vacía
        self.catalog=json.loads(catalog.read_text(encoding='utf-8')) if catalog.is_file() else dict(schema=1,products=[])
        if self.catalog.get('schema')!=1:raise ValueError('Catálogo no compatible')
    def products(self):return self.catalog['products']
    def product(self,identifier):
        return next(p for p in self.products() if p['id']==identifier)
    def preferences(self):
        path=self.data/'locations.json';return json.loads(path.read_text('utf-8')) if path.is_file() else {}
    def remember(self,identifier,path):
        self.product(identifier);path=Path(path).resolve()
        expected=self.product(identifier)['executable'];accepted={expected.casefold()}
        if identifier=='cantoria':accepted.add('cantoria.exe')
        if not path.is_file() or path.name.casefold() not in accepted:raise ValueError(f'Selecciona el ejecutable de {self.product(identifier)["name"]}')
        doc=self.preferences();doc[identifier]=str(path);temporary=self.data/'locations.tmp';temporary.write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8');os.replace(temporary,self.data/'locations.json')
    def find(self,identifier):
        p=self.product(identifier);registered=self.store.registry().get(identifier)
        if registered:
            executable=safe_path(self.store.root,registered['active'])/p['executable']
            if executable.is_file():
                # Otra compilación de la misma versión también es una actualización: se compara el paquete
                known=registered.get('archive','');update=known!=p['sha256'] if known else registered['version']!=p['version']
                return dict(path=executable,managed=True,version=registered['version'],update=update and self.package(identifier).is_file())
        preferred=self.preferences().get(identifier)
        if preferred and Path(preferred).is_file():return dict(path=Path(preferred),managed=False,version='',update=False)
        return self.existing(identifier)
    def existing(self,identifier):
        """Instalación hecha fuera del Hub; su versión no se sabe y no se inventa."""
        candidates=[]
        if identifier=='cantoria':
            candidates=sorted((self.root/'Programs').glob('Cantoria-*/CantoriaApp.exe'),key=lambda p:tuple(int(n) for n in re.findall(r'\d+',p.parent.name)),reverse=True)
        if identifier=='allforone':
            where=registered_afo()
            candidates=[where/'AllForOne.exe'] if where else []
            candidates+=[self.root/'EXE/AllForOne.exe',Path(os.environ.get('LOCALAPPDATA',str(self.data)))/'Programs/AllForOne/AllForOne.exe']
        for path in candidates:
            if path.is_file():return dict(path=path,managed=False,version='',update=False)
        return None
    def models(self):
        """Modelos de IA (gigas) comunes a todas las versiones: los de un AllForOne ya instalado o los del Hub."""
        found=[self.preferences().get('allforone')];other=self.existing('allforone');found.append(other and other['path'])
        for exe in found:
            if exe and (Path(exe).parent/'modelos').is_dir():return Path(exe).parent/'modelos'
        return self.data/'Models'
    def userdata(self):
        """Canciones y ajustes de AllForOne: los de la instalación que ya había, para que abrir desde el Hub no muestre
        una biblioteca vacía. Solo si no hay ninguna, los del Hub."""
        found=[self.preferences().get('allforone')];other=self.existing('allforone');found.append(other and other['path'])
        for exe in found:
            if exe and (Path(exe).parent/'datos').is_dir():return Path(exe).parent/'datos'
        return self.data/'UserData/AllForOne'
    def package(self,identifier):
        return safe_path(self.root,self.product(identifier)['archive'])
    def install(self,identifier,progress=lambda text:None):
        p=self.product(identifier);archive=self.package(identifier)
        if not archive.is_file():raise FileNotFoundError('No se encuentra el paquete incluido. Reinstala AF Hub con el instalador completo.')
        progress('Comprobando el paquete…')
        if digest(archive)!=p['sha256']:raise ValueError('El paquete está incompleto o dañado. Reinstala AF Hub.')
        for old in self.data.glob('unpack-*'):                # restos de una instalación cortada
            owner=old.name.split('-')[1]
            if owner.isdigit() and not alive(int(owner)) and not old.is_symlink():shutil.rmtree(old,ignore_errors=True)
        stage=Path(tempfile.mkdtemp(prefix=f'unpack-{os.getpid()}-',dir=self.data))
        try:
            with zipfile.ZipFile(archive) as z:
                manifest_info=z.getinfo('package.json')
                if manifest_info.file_size>4*1024*1024:raise ValueError('Manifiesto demasiado grande')
                manifest=json.loads(z.read(manifest_info))
                if manifest.get('id')!=identifier or manifest.get('version')!=p['version']:raise ValueError('El paquete no corresponde al programa seleccionado')
                expected=manifest.get('files',{})
                if not isinstance(expected,dict) or not expected or len(expected)>20000:raise ValueError('Manifiesto inválido')
                if p['executable'] not in expected:raise ValueError('Falta el ejecutable del programa')
                names=set();total=0
                for member in z.infolist():
                    if member.is_dir():continue
                    safe_path(stage,member.filename)
                    if member.filename.casefold() in names or stat.S_ISLNK(member.external_attr>>16):raise ValueError('Paquete con enlaces o nombres duplicados')
                    names.add(member.filename.casefold());total+=member.file_size
                    if member.filename!='package.json' and member.filename not in expected:raise ValueError('Contenido ajeno al manifiesto')
                if total>p['unpacked_bytes']+4*1024*1024:raise ValueError('Tamaño del paquete no válido')
                if shutil.disk_usage(self.data).free<total*2+128*1024*1024:raise ValueError('No hay espacio suficiente para instalar. Libera espacio y vuelve a intentarlo.')
                progress('Preparando los archivos…')
                for member in z.infolist():
                    if member.is_dir():continue
                    target=safe_path(stage,member.filename);target.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(member) as source,target.open('wb') as destination:shutil.copyfileobj(source,destination,1024*1024)
            progress('Verificando e instalando…')
            destination=self.store.install(stage,p['sha256'])
            if not (destination/p['executable']).is_file():raise ValueError('La instalación no contiene el ejecutable esperado')
            return destination
        finally:
            # stage is always a mkdtemp child created by this operation.
            if stage.parent==self.data and stage.name.startswith('unpack-'):shutil.rmtree(stage)
    def launch(self,identifier,extra=()):
        installed=self.find(identifier)
        if not installed:raise FileNotFoundError('Instala primero este programa')
        executable=installed['path'];environment=os.environ.copy()
        if installed['managed']:
            environment['AF_ROOT']=str(executable.parent)
            if identifier=='allforone':
                userdata=self.userdata();userdata.mkdir(parents=True,exist_ok=True);environment['AFO_DATA_DIR']=str(userdata)
                models=self.models()
                for variable,folder in (('AFO_ACESTEP_MODELS','acestep'),('AFO_MIDI_MODELS','midi'),('AFO_DEMUCS_MODELS','demucs')):
                    (models/folder).mkdir(parents=True,exist_ok=True);environment.setdefault(variable,str(models/folder))
        return subprocess.Popen([str(executable),*extra],cwd=executable.parent,env=environment)
