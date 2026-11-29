"""Construye paquetes sin datos del usuario usando distribuciones ya publicadas localmente."""
import hashlib,json,re,shutil,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
out=root/'HubPackages';out.mkdir(exist_ok=True);catalog=root/'HubCatalog';catalog.mkdir(exist_ok=True)
products=[]
def newest(folder,pattern):
    """La distribución más nueva por número de versión: el catálogo no se queda en una versión escrita a mano."""
    found=[(tuple(map(int,m.group(1).split('.'))),p,m.group(1)) for p in folder.glob(pattern) if (m:=re.search(r'-(\d+\.\d+\.\d+)(?:-win64\.zip)?$',p.name))]
    if not found:sys.exit(f'No hay ninguna distribución {pattern} en {folder}: empaquétala primero')
    _,path,version=max(found);return path,version
cantoria,cantoria_version=newest(root/'Programs','Cantoria-*')
afo,afo_version=newest(root/'release','AllForOne-*-win64.zip')
definitions=[dict(id='cantoria',name='Cantoria',version=cantoria_version,executable='CantoriaApp.exe',tagline='Encuentra tu voz.',description='Entrena canto, crea ejercicios por escala y explora tus grabaciones. Practica libremente con tu propia canción.'),
dict(id='allforone',name='AllForOne',version=afo_version,executable='AllForOne.exe',tagline='Dale forma a tu música.',description='Tu estudio de producción: grabación, instrumentos, edición, mezcla y masterización en una aplicación.')]
for product in definitions:
    identifier=product['id'];stage=root/'.cache'/('hub-package-'+identifier);stage.mkdir(exist_ok=True)
    if any(stage.iterdir()):raise RuntimeError('Se necesita una carpeta de empaquetado nueva: '+str(stage))
    if identifier=='cantoria':
        source=cantoria
        for path in source.rglob('*'):
            if path.is_file():target=stage/path.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    else:
        with zipfile.ZipFile(afo) as source:
            for member in source.infolist():
                if member.is_dir():continue
                rel=Path(member.filename).relative_to('AllForOne')
                if '..' in rel.parts or rel.is_absolute():raise ValueError('Ruta de distribución inválida')
                target=stage/rel;target.parent.mkdir(parents=True,exist_ok=True)
                with source.open(member) as src,target.open('wb') as dst:shutil.copyfileobj(src,dst,1024*1024)
    files={};total=0
    for path in stage.rglob('*'):
        if path.is_file():
            with path.open('rb') as f:files[path.relative_to(stage).as_posix()]=hashlib.file_digest(f,'sha256').hexdigest()
            total+=path.stat().st_size
    (stage/'package.json').write_text(json.dumps(dict(schema=1,id=identifier,version=product['version'],files=files),ensure_ascii=False,indent=2),encoding='utf-8')
    archive=out/f'{identifier}-{product["version"]}.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in stage.rglob('*'):
            if path.is_file():z.write(path,path.relative_to(stage).as_posix())
    with archive.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    product.update(archive=archive.relative_to(root).as_posix(),sha256=sha,unpacked_bytes=total,download_bytes=archive.stat().st_size)
    products.append(product);print(identifier,total,archive.stat().st_size,flush=True)
(catalog/'catalog.json').write_text(json.dumps(dict(schema=1,products=products),ensure_ascii=False,indent=2),encoding='utf-8')
