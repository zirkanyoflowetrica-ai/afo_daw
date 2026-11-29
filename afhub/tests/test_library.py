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
