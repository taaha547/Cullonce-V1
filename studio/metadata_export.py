"""Standard XMP sidecar on exported copies only; original metadata is untouched."""
import json
from datetime import datetime
from xml.etree import ElementTree as ET


def write_xmp(destination, data, collection):
    ns={'x':'adobe:ns:meta/','rdf':'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
        'xmp':'http://ns.adobe.com/xap/1.0/','dc':'http://purl.org/dc/elements/1.1/'}
    for key,value in ns.items():ET.register_namespace(key,value)
    root=ET.Element('{'+ns['x']+'}xmpmeta');rdf=ET.SubElement(root,'{'+ns['rdf']+'}RDF')
    description=ET.SubElement(rdf,'{'+ns['rdf']+'}Description',{'{'+ns['rdf']+'}about':''})
    ET.SubElement(description,'{'+ns['xmp']+'}Label').text='Selected'
    if data.get('date_taken'):
        try:
            try:date=datetime.strptime(data['date_taken'],'%Y:%m:%d %H:%M:%S')
            except ValueError:date=datetime.fromisoformat(data['date_taken'])
            ET.SubElement(description,'{'+ns['xmp']+'}CreateDate').text=date.isoformat()
        except ValueError:pass
    rating=data.get('star_rating')
    if rating is not None:ET.SubElement(description,'{'+ns['xmp']+'}Rating').text=str(rating)
    subject=ET.SubElement(description,'{'+ns['dc']+'}subject');bag=ET.SubElement(subject,'{'+ns['rdf']+'}Bag')
    tags=data.get('tags') or []
    if isinstance(tags,str):
        try:tags=json.loads(tags)
        except ValueError:tags=[x.strip() for x in tags.split(',') if x.strip()]
    if not isinstance(tags,list):tags=[]
    for tag in [str(t) for t in tags if isinstance(t,str)]+[collection]:ET.SubElement(bag,'{'+ns['rdf']+'}li').text=tag
    with destination.open('xb') as stream:ET.ElementTree(root).write(stream,encoding='utf-8',xml_declaration=True)
