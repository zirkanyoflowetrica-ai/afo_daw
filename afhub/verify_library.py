"""Instalación completa aislada de ambos paquetes y comprobación de arranque."""
import json,os,shutil,time
from pathlib import Path
from afhub.service import Library,digest
import afhub.service
afhub.service.registered_afo=lambda:None   # aislada: el AllForOne instalado en este equipo no cuenta
root=Path(__file__).resolve().parents[1];target=root/'.cache/afhub-library-test';target.mkdir(exist_ok=True)
if (target/'HubCatalog').exists():raise RuntimeError('Usa un destino nuevo para repetir la prueba')
shutil.copytree(root/'HubCatalog',target/'HubCatalog');(target/'HubPackages').mkdir()
for path in (root/'HubPackages').glob('*.zip'):os.link(path,target/'HubPackages'/path.name)
data=root/'logs/afhub/managed-test';library=Library(target,data);report={}
original=digest(root/'EXE/AllForOne.exe');os.environ['CANTORIA_DATA']=str(data/'Cantoria-test-data')
for identifier in ('cantoria','allforone'):
    assert library.find(identifier) is None
    started=time.monotonic();destination=library.install(identifier,lambda s:print(identifier,s,flush=True));assert not library.store.verify(identifier)
    proc=library.launch(identifier,('--smoke-test',) if identifier=='cantoria' else ('--help',))
    code=proc.wait(timeout=45);assert code==0,(identifier,code)
    report[identifier]=dict(installed=True,verified=True,exit=code,seconds=round(time.monotonic()-started,2),directory=str(destination))
assert original==digest(root/'EXE/AllForOne.exe');report['existing_daw_unchanged']=True
(root/'logs/afhub/library-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
