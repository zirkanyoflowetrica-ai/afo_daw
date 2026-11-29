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
from .runtime_store import RuntimeStore,safe_path

def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def ecosystem_root():
    if os.environ.get('AF_ROOT'):return Path(os.environ['AF_ROOT']).resolve()
    if getattr(sys,'frozen',False):return Path(sys.executable).resolve().parents[2]
    return Path(__file__).resolve().parents[2]

def hub_data():return Path(os.environ.get('AFHUB_DATA',str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'AFHub')))

class Library:
    def __init__(self,root=None,data=None):
        self.root=Path(root or ecosystem_root()).resolve();self.data=Path(data or hub_data()).resolve();self.data.mkdir(parents=True,exist_ok=True)
        self.store=RuntimeStore(self.data/'Apps');self.catalog=json.loads((self.root/'HubCatalog/catalog.json').read_text(encoding='utf-8'))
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
            if executable.is_file():return dict(path=executable,managed=True,version=registered['version'])
        preferred=self.preferences().get(identifier)
        if preferred and Path(preferred).is_file():return dict(path=Path(preferred),managed=False,version='')
        candidates=[]
        if identifier=='cantoria':
            candidates=sorted((self.root/'Programs').glob('Cantoria-*/CantoriaApp.exe'),key=lambda p:tuple(int(n) for n in re.findall(r'\d+',p.parent.name)),reverse=True)
        if identifier=='allforone':
            candidates=[self.root/'EXE/AllForOne.exe',Path(os.environ.get('LOCALAPPDATA',str(self.data)))/'Programs/AllForOne/AllForOne.exe']
        for path in candidates:
            if path.is_file():return dict(path=path,managed=False,version=p['version'])
        return None
    def package(self,identifier):
        return safe_path(self.root,self.product(identifier)['archive'])
    def install(self,identifier,progress=lambda text:None):
        p=self.product(identifier);archive=self.package(identifier)
        if not archive.is_file():raise FileNotFoundError('No se encuentra el paquete incluido. Reinstala AF Hub con el instalador completo.')
        progress('Comprobando el paquete…')
        if digest(archive)!=p['sha256']:raise ValueError('El paquete está incompleto o dañado. Reinstala AF Hub.')
        stage=Path(tempfile.mkdtemp(prefix='unpack-',dir=self.data))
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
            destination=self.store.install(stage)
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
                userdata=self.data/'UserData/AllForOne';userdata.mkdir(parents=True,exist_ok=True);environment['AFO_DATA_DIR']=str(userdata)
        return subprocess.Popen([str(executable),*extra],cwd=executable.parent,env=environment)
