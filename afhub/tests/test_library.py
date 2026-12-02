import hashlib,json,zipfile
from pathlib import Path
import pytest
from afhub.service import Library
from afhub.runtime_store import safe_path

def setup(root,files=None):
    files=files or {'CantoriaApp.exe':b'fixture executable','_internal/library.dll':b'dependency'}
    manifest=dict(schema=1,id='cantoria',version='1.0',files={k:hashlib.sha256(v).hexdigest() for k,v in files.items()})
    archive=root/'HubPackages/cantoria.zip';archive.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr('package.json',json.dumps(manifest))
        for name,data in files.items():z.writestr(name,data)
    p=dict(id='cantoria',name='Cantoria',version='1.0',executable='CantoriaApp.exe',archive='HubPackages/cantoria.zip',sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),unpacked_bytes=sum(map(len,files.values())),download_bytes=archive.stat().st_size)
    (root/'HubCatalog').mkdir(exist_ok=True);(root/'HubCatalog/catalog.json').write_text(json.dumps(dict(schema=1,products=[p])))
    return p

def test_install_preserve_update_and_verify(tmp_path):
    root=tmp_path/'root';root.mkdir();setup(root);lib=Library(root,tmp_path/'data');assert not lib.find('cantoria')
    destination=lib.install('cantoria');assert lib.find('cantoria')['managed'];assert not lib.store.verify('cantoria')
    userdata=lib.data/'UserData/song.afo';userdata.parent.mkdir();userdata.write_text('project')
    other=lib.install('cantoria');assert other!=destination;assert destination.is_dir();assert userdata.read_text()=='project'
    (other/'_internal/library.dll').write_bytes(b'corrupt');assert lib.store.verify('cantoria')==['_internal/library.dll']

def test_invalid_package_does_not_replace_active(tmp_path):
    root=tmp_path/'root';root.mkdir();setup(root);lib=Library(root,tmp_path/'data');original=lib.install('cantoria')
    lib.package('cantoria').write_bytes(b'broken')
    with pytest.raises(ValueError):lib.install('cantoria')
    assert lib.find('cantoria')['path'].parent==original

@pytest.mark.parametrize('name',['../escape','/absolute','C:/escape','_internal/../../escape','data\\wrong','file:stream','CON.txt','a/..','a.','a/','a//b'])
def test_paths_are_contained(tmp_path,name):
    with pytest.raises(ValueError):safe_path(tmp_path,name)

def test_external_detected_and_not_replaced(tmp_path):
    root=tmp_path/'root';root.mkdir();setup(root);exe=root/'Programs/Cantoria-0.3.0/CantoriaApp.exe';exe.parent.mkdir(parents=True);exe.write_bytes(b'existing')
    lib=Library(root,tmp_path/'data');found=lib.find('cantoria');assert not found['managed']
    lib.install('cantoria');assert exe.read_bytes()==b'existing'

def test_locate_existing_and_argv_launch(tmp_path,monkeypatch):
    root=tmp_path/'root';root.mkdir();setup(root);lib=Library(root,tmp_path/'data');exe=tmp_path/'CantoriaApp.exe';exe.write_bytes(b'fixture');lib.remember('cantoria',exe)
    calls=[];monkeypatch.setattr('afhub.service.subprocess.Popen',lambda args,**kwargs:calls.append((args,kwargs)))
    lib.launch('cantoria');assert calls[0][0]==[str(exe)]
    assert calls[0][1]['cwd']==exe.parent

def test_una_compilacion_nueva_se_ofrece_y_se_instala(tmp_path):
    root=tmp_path/'root';root.mkdir();setup(root);lib=Library(root,tmp_path/'data');first=lib.install('cantoria');assert not lib.find('cantoria')['update']
    setup(root,{'CantoriaApp.exe':b'build 2'});lib=Library(root,tmp_path/'data');assert lib.find('cantoria')['update']
    second=lib.install('cantoria');found=lib.find('cantoria');assert not found['update'] and found['path'].read_bytes()==b'build 2' and first.is_dir() and second!=first

def test_instalacion_cortada_no_bloquea(tmp_path):
    import subprocess,sys
    root=tmp_path/'root';root.mkdir();setup(root);lib=Library(root,tmp_path/'data')
    dead=subprocess.Popen([sys.executable,'-c','pass']);dead.wait()
    (lib.store.root/'.operation.lock').write_text(str(dead.pid));(lib.data/f'unpack-{dead.pid}-x').mkdir()
    lib.install('cantoria');assert lib.find('cantoria') and not list(lib.data.glob('unpack-*'))

def test_instalacion_en_curso_se_respeta(tmp_path):
    import os
    root=tmp_path/'root';root.mkdir();setup(root);lib=Library(root,tmp_path/'data')
    lock=lib.store.root/'.operation.lock';lock.write_text(str(os.getpid()))
    with pytest.raises(ValueError,match='en curso'):lib.install('cantoria')
    assert lock.is_file() and not lib.find('cantoria')

def afo(root,data,monkeypatch):
    p=setup(root);z=root/p['archive'];body=b'afo exe'
    with zipfile.ZipFile(z,'w') as f:
        f.writestr('package.json',json.dumps(dict(schema=1,id='allforone',version='1.0',files={'AllForOne.exe':hashlib.sha256(body).hexdigest()})));f.writestr('AllForOne.exe',body)
    p.update(id='allforone',name='AllForOne',executable='AllForOne.exe',sha256=hashlib.sha256(z.read_bytes()).hexdigest())
    (root/'HubCatalog/catalog.json').write_text(json.dumps(dict(schema=1,products=[p])))
    monkeypatch.setenv('LOCALAPPDATA',str(root/'sin_nada'));monkeypatch.setattr('afhub.service.registered_afo',lambda:None)
    for v in ('AFO_ACESTEP_MODELS','AFO_MIDI_MODELS','AFO_DEMUCS_MODELS'):monkeypatch.delenv(v,raising=False)
    calls=[];monkeypatch.setattr('afhub.service.subprocess.Popen',lambda args,**k:calls.append(k['env']));return Library(root,data),calls

def test_los_modelos_de_ia_son_comunes_a_todas_las_versiones(tmp_path,monkeypatch):
    root=tmp_path/'root';root.mkdir();lib,calls=afo(root,tmp_path/'data',monkeypatch);lib.install('allforone');lib.launch('allforone')
    assert Path(calls[0]['AFO_ACESTEP_MODELS'])==lib.data/'Models/acestep' and Path(calls[0]['AFO_DATA_DIR'])==lib.data/'UserData/AllForOne'
    assert (lib.data/'Models/demucs').is_dir()

def test_se_aprovechan_los_modelos_del_daw_existente(tmp_path,monkeypatch):
    root=tmp_path/'root';(root/'EXE/modelos/acestep').mkdir(parents=True);(root/'EXE/AllForOne.exe').write_bytes(b'x')
    lib,calls=afo(root,tmp_path/'data',monkeypatch);lib.install('allforone');lib.launch('allforone')
    assert Path(calls[0]['AFO_ACESTEP_MODELS'])==root/'EXE/modelos/acestep' and lib.find('allforone')['managed']

def test_sin_catalogo_la_biblioteca_abre_vacia(tmp_path):
    root=tmp_path/"root";root.mkdir();assert Library(root,tmp_path/"data").products()==[]

def test_abrir_desde_el_hub_usa_las_canciones_de_la_instalacion_existente(tmp_path,monkeypatch):
    root=tmp_path/'root';root.mkdir();otra=tmp_path/'E/AFO/EXE';(otra/'datos/biblioteca').mkdir(parents=True);(otra/'modelos').mkdir()
    (otra/'AllForOne.exe').write_bytes(b'x');lib,calls=afo(root,tmp_path/'data',monkeypatch)
    monkeypatch.setattr('afhub.service.registered_afo',lambda:otra)   # instalada fuera de la carpeta del Hub
    lib.install('allforone');lib.launch('allforone')
    assert Path(calls[0]['AFO_DATA_DIR'])==otra/'datos' and Path(calls[0]['AFO_ACESTEP_MODELS'])==otra/'modelos/acestep'

def test_la_version_del_hub_es_la_misma_en_todas_partes():
    import re;from afhub import __version__ as v;base=Path(__file__).resolve().parents[1]
    for name in ('launcher.cpp','installer.iss','package.ps1','verify_installer.ps1'):
        found=set(re.findall(r'AFHub-(\d+\.\d+\.\d+)',(base/name).read_text(encoding='utf-8')))
        assert found=={v},(name,found)   # el launcher abre Programs/AFHub-<versión>: si no coincide, el Hub instalado no arranca
