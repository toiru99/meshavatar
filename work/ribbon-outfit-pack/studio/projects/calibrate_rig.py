from pathlib import Path
import json
root=Path(__file__).resolve().parents[2]
rig_file=root/'characters/altangee-ribbon/rig.draft.json'
rig=json.loads(rig_file.read_bytes())
nodes={"curl":[[625,153],[589,102],[594,45],[640,17],[682,26],[711,67]],"fringeLeft":[[604,174],[534,266],[481,365],[473,467]],"fringeMiddle":[[618,173],[612,291],[610,405],[660,500]],"fringeRight":[[646,174],[700,275],[744,376],[782,457]],"lockLeft":[[430,460],[458,601],[517,748],[407,847],[393,932],[483,1030],[402,1131],[450,1191]],"outerLeft":[[342,531],[356,715],[221,797],[149,905],[232,1008],[93,1116],[141,1218]],"lockRight":[[821,472],[802,600],[739,746],[842,847],[871,932],[794,1029],[857,1136],[789,1190]],"outerRight":[[888,616],[921,706],[1076,791],[1122,904],[1033,1016],[1159,1115],[1101,1212]],"ribbonFront":[[911,429],[890,460],[880,499],[878,527]],"ribbonBack":[[914,438],[909,511],[904,579],[907,644]],"ribbonOuter":[[923,437],[938,512],[955,579],[954,636]]}
for strand in rig['strands']:
    strand['nodes']=nodes[strand['name']]
rig_file.write_text(json.dumps(rig,indent=2)+'\n',encoding='utf8')

