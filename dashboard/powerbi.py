"""Generate a portable native PBIP with local embedded Power Query snapshots."""
import json,csv,zlib,base64,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'PowerBI'
model=out/'Alberta.SemanticModel'
report=out/'Alberta.Report'
definition=report/'definition'
base='https://developer.microsoft.com/json-schemas/fabric/'
def save(path,obj,schema=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    if schema:obj={'$schema':base+schema+'/schema.json',**obj}
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
save(out/'Alberta.pbip',dict(version='1.0',artifacts=[{'report':{'path':report.name}}],settings={'enableAutoRecovery':True}),'pbip/pbipProperties/1.0.0')
save(report/'definition.pbir',dict(version='4.0',datasetReference={'byPath':{'path':'../'+model.name}}),'item/report/definitionProperties/2.0.0')
save(model/'definition.pbism',dict(version='1.0',settings={}),'item/semanticModel/definitionProperties/1.0.0')
prefix='item/report/definition/'
save(definition/'version.json',dict(version='2.0.0'),prefix+'versionMetadata/1.0.0')
save(definition/'report.json',dict(themeCollection={'baseTheme':dict(name='CY24SU10',reportVersionAtImport='5.59',type='SharedResources')}),prefix+'report/2.0.0')
def read(name):
    with (root/'reports'/(name+'.csv')).open() as f:return list(csv.DictReader(f))
tables={}
def table(name,rows,fields):
    columns=[];trans=[]
    for col in fields:
        text=col in 'Month Product Operator Zone Cohort Well Facility Direction'.split()
        columns.append(dict(name=col,dataType='string' if text else 'double',sourceColumn=col,summarizeBy='none'))
        trans.append('{"'+col+'", '+('type text' if text else 'type number')+'}')
    vals=[[r[k] or None for k in fields.values()] for r in rows]
    encoded=base64.b64encode(zlib.compress(json.dumps(vals,separators=(',',':')).encode(),9)[2:-4]).decode()
    chunks=[encoded[i:i+24000] for i in range(0,len(encoded),24000)]
    m=['let','  Bytes = Binary.FromText(Text.Combine({'+','.join(json.dumps(c) for c in chunks)+'}), BinaryEncoding.Base64),',
       '  Rows = Json.Document(Binary.Decompress(Bytes, Compression.Deflate)),',
       '  Source = Table.FromRows(Rows, {'+', '.join(json.dumps(c) for c in fields)+'}),',
       '  Typed = Table.TransformColumnTypes(Source, {'+', '.join(trans)+'}, "en-US")','in','  Typed']
    tables[name]=dict(name=name,columns=columns,partitions=[dict(name=name,mode='import',source=dict(type='m',expression=m))],measures=[])
summary=read('executive_monthly')
common=dict(Month='month_start',Product='product_id')
for name,source,fields in [
 ('Output','executive_monthly',dict(Volume='volume',Active='active_ids',Growth='yoy_pct',Productivity='daily_per_active_id')),
 ('Peers','operator_monthly',dict(Operator='operator_name',Volume='volume',Position='volume_rank',Share='share_pct',Growth='yoy_pct',Active='active_ids')),
 ('Zones','region_monthly',dict(Zone='facility_zone',Volume='volume')),
 ('Checks','quality_monthly',dict(Records='records',Complete='core_complete_pct',Duplicates='excess_keys',Coverage='hours_reported_pct',Masked='masked_hours',Missing='blank_hours',Drops='drops',Rises='rises',Calendar='calendar_review')),
 ('Gaps','gap_monthly',dict(Returns='returning_after_gap',Skipped='unobserved_months')),
 ('Review','rate_review',dict(Well='well_id',Facility='facility_id',Direction='rate_flag',Previous='previous_rate',Current='daily_rate',Change='mom_rate_pct',Operator='operator_id'))]:
    rows=read(source)
    for r in rows:r['month_start']=r['month_start'][:7]
    table(name,rows,{**common,**fields})
table('Bridge',read('arc_bridge'),dict(Product='product_id',Cohort='cohort',Delta='volume_change'))
table('Period',[{'m':m} for m in sorted(set(r['month_start'][:7] for r in summary))],{'Month':'m'})
table('Fuel',[{'p':'GAS'},{'p':'OIL'}],{'Product':'p'})
measures={}
def measure(t,label,col,fmt='#,0',period=True,agg='SUM',extra='',scale=''):
    filters=["KEEPFILTERS('"+t+"'[Product] = fuelCode)"]
    if period:filters.append("KEEPFILTERS('"+t+"'[Month] = monthCode)")
    if extra:filters.append(extra)
    exp="""VAR fuelCode = SELECTEDVALUE('Fuel'[Product], "GAS")
VAR monthCode = SELECTEDVALUE('Period'[Month], "2026-10")
RETURN CALCULATE("""+agg+"('"+t+"'["+col+"]), "+', '.join(filters)+')'+scale
    tables[t]['measures'].append(dict(name=label,expression=exp,formatString=fmt))
    measures[label]=t
pct='0.00%;-0.00%;0.00%'
for label,col in [('Reported volume','Volume'),('Active IDs','Active'),('Annual change','Growth'),('Daily per ID','Productivity')]:
    measure('Output',label,col,pct if col=='Growth' else '#,0.00' if col=='Productivity' else '#,0',scale='/100' if col=='Growth' else '')
measure('Output','Monthly volume','Volume',period=False)
measure('Zones','Zone volume','Volume')
for label,col in [('Rank by volume','Position'),('Operator volume','Volume'),('Dataset share','Share'),('YoY','Growth'),('Producing IDs','Active')]:
    measure('Peers',label,col,pct if col in ['Share','Growth'] else '#,0',scale='/100' if col in ['Share','Growth'] else '')
measure('Bridge','ARC net change','Delta','#,0.0',False)
for label,col in [('Prior daily rate','Previous'),('Current daily rate','Current'),('Rate change','Change')]:
    measure('Review',label,col,pct if col=='Change' else '#,0.00',agg='SELECTEDVALUE',scale='/100' if col=='Change' else '')
for label,col in [('Rows reported','Records'),('Core complete','Complete'),('Duplicate rows','Duplicates'),('Hours coverage','Coverage'),('Blank hours','Missing'),('Masked hours','Masked'),('Calendar flags','Calendar'),('Decrease flags','Drops'),('Increase flags','Rises')]:
    measure('Checks',label,col,pct if col in ['Complete','Coverage'] else '#,0',scale='/100' if col in ['Complete','Coverage'] else '')
measure('Checks','Coverage trend','Coverage',pct,False,scale='/100')
measure('Gaps','IDs returning','Returns')
measure('Gaps','Months absent','Skipped')
save(model/'model.bim',dict(name='Alberta',compatibilityLevel=1600,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',tables=list(tables.values()))))
def ident(s):return hashlib.sha256(s.encode()).hexdigest()[:20]
def literal(v):return {'expr':{'Literal':{'Value':v}}}
def string(v):return literal("'"+v.replace("'","''")+"'")
def color(v):return {'solid':{'color':string(v)}}
def props(**kwargs):return [dict(properties=kwargs)]
def field(key):
    if '.' in key:
        t,f=key.split('.')
        assert f in [x['name'] for x in tables[t]['columns']]
        kind='Column'
    else:t,f,kind=measures[key],key,'Measure'
    return dict(field={kind:dict(Expression={'SourceRef':{'Entity':t}},Property=f)},queryRef=t+'.'+f,nativeQueryRef=f)
def visual(vtype,title,x,y,w,h,roles,sort=None):
    global seq
    seq+=1
    name=ident(page+str(seq))
    query=dict(queryState={role:dict(projections=[field(k) for k in keys]) for role,keys in roles.items()})
    if sort:query['sortDefinition']=dict(sort=[dict(field=field(sort[0])['field'],direction=sort[1])])
    style=dict(title=props(show=literal('true'),text=string(title),fontColor=color('#153949'),fontSize=literal('12D')),
        background=props(show=literal('true'),color=color('#FFFFFF'),transparency=literal('0D')),
        border=props(show=literal('true'),color=color('#DAE5EB'),radius=literal('9D')))
    v=dict(visualType=vtype,query=query,visualContainerObjects=style)
    if vtype=='slicer':v['objects']=dict(data=props(mode=string('Dropdown')),selection=props(singleSelect=literal('true')),header=props(show=literal('false')))
    if vtype in ('lineChart','barChart','clusteredBarChart'):v['objects']=dict(dataPoint=props(defaultColor=color('#0A827B')))
    save(loc/'visuals'/name/'visual.json',dict(name=name,position=dict(x=x,y=y,width=w,height=h,z=seq*1000,tabOrder=seq),visual=v),prefix+'visualContainer/2.1.0')
pages=[]
for i,title in enumerate(['Executive overview','Operational performance','Data quality']):
    page=ident(title);pages.append(page);loc=definition/'pages'/page;seq=0
    save(loc/'page.json',dict(name=page,displayName=title,displayOption='FitToPage',width=1280,height=800,objects=dict(background=props(color=color('#EFF4F6'),transparency=literal('0D')))),prefix+'page/2.0.0')
    visual('slicer',title+'   |   Reporting month  ·  default 2026-10',20,15,605,86,{'Values':['Period.Month']})
    visual('slicer','Product   |   GAS in 1,000 m³ (default)   •   OIL incl. bitumen in m³',640,15,620,86,{'Values':['Fuel.Product']})
    cards=[['Reported volume','Annual change','Active IDs','Daily per ID'],['Active IDs','Daily per ID','Decrease flags','Increase flags'],['Rows reported','Core complete','Duplicate rows','Hours coverage']][i]
    for j,k in enumerate(cards):visual('card',k,20+j*313,115,301,124,{'Values':[k]})
    if i==0:
        visual('lineChart','Monthly production  |  Full period',20,254,780,255,{'Category':['Output.Month'],'Y':['Monthly volume']},('Output.Month','Ascending'))
        visual('clusteredBarChart','Facility survey zones',815,254,445,255,{'Category':['Zones.Zone'],'Y':['Zone volume']})
        visual('tableEx','Operator comparison  |  Selected month',20,524,1240,255,{'Values':['Peers.Operator','Rank by volume','Operator volume','Dataset share','YoY','Producing IDs']},('Rank by volume','Ascending'))
    elif i==1:
        visual('clusteredBarChart','ARC Resources  |  Change by cohort, 12 months ending Oct 2026 vs Oct 2025',20,254,1240,226,{'Category':['Bridge.Cohort'],'Y':['ARC net change']})
        visual('tableEx','Rate review  |  Selected month, reporting operator ID and daily rates',20,494,1240,285,{'Values':['Review.Operator','Review.Well','Review.Facility','Review.Direction','Prior daily rate','Current daily rate','Rate change']},('Rate change','Ascending'))
    else:
        visual('lineChart','Reported hours coverage  |  Full period',20,254,1240,256,{'Category':['Checks.Month'],'Y':['Coverage trend']},('Checks.Month','Ascending'))
        for j,k in enumerate(['Blank hours','Masked hours','Calendar flags','IDs returning','Months absent','Decrease flags']):
            visual('card',k,20+j%3*418,525+j//3*130,404,120,{'Values':[k]})
save(definition/'pages/pages.json',dict(pageOrder=pages,activePageName=pages[0]),prefix+'pagesMetadata/1.0.0')
