"""Fit the RC9 headset to AstraScout, preserving the original GLB and credits."""

from pathlib import Path


def headset(web):
    """Run after public_scene.prepare, scene111.fix and scene113.enhance."""
    root = Path(web)
    avatar, overlay = root / "avatar.js", root / "overlay.js"
    original, ui = (p.read_text("utf8") for p in (avatar, overlay))
    current=ui
    ui=desktop_hints127(ui)
    if "function headset119(" in original and "api.conversation119=" in ui:
        if ui!=current:overlay.write_text(ui,"utf8")
        return
    for anchor in ("function scout(scene,root){", "window.AstraOverlay.model='AstraScout';",
                   "motion.value.set(stride,state==='speaking'?level:0,turn,gesture);",
                   "vec3 face=q-vec3(.0,.824,.008);", "face.xz=spin(uEmotion.z)*face.xz;",
                   "v.y+=.003*sin(time*2.)*smoothstep(.55,.78,h);"):
        if original.count(anchor) != 1:
            raise RuntimeError("Unexpected AstraScout rig: " + anchor)
    hook = "const mode=String(e.data).slice(5);"
    if ui.count(hook) != 1 or not (root/"BufferGeometryUtils.js").is_file():
        raise RuntimeError("Missing WebView mode hook or Three.js utilities")
    ui = ui.replace(hook, hook + "\n   api.conversation119=mode==='talk';")
    original = original.replace("function scout(scene,root){", HEADSET + "\nfunction scout(scene,root){")
    original = original.replace("window.AstraOverlay.model='AstraScout';",
                                "window.AstraOverlay.model='AstraScout';\n const wear119=headset119(root);")
    hook = "motion.value.set(stride,state==='speaking'?level:0,turn,gesture);"
    original = original.replace(hook, hook + "\n   wear119(t,seat,alert,motion.value.y,astraExpression.value);")
    avatar.write_text(original, "utf8")
    overlay.write_text(ui, "utf8")


def desktop_hints127(ui):
    """Keep the bundled desktop-only overlay in sync with actual input state."""
    if "function stance127(" in ui:return ui
    anchor="document.body.append(patrol);"
    branch="if(String(e.data).startsWith('mode ')){"
    if ui.count(anchor)!=1 or ui.count(branch)!=1:
        raise RuntimeError("Missing desktop WebView listeners")
    ui=ui.replace(anchor,anchor+DESKTOP127)
    return ui.replace(branch,"""if(String(e.data).startsWith("stance ")){
   stance127(String(e.data).slice(7));return;
 }
 """+branch)


DESKTOP127 = r"""
const hint127=document.createElement('aside');
hint127.id='wake127';hint127.setAttribute('role','status');
const hintStyle127=document.createElement('style');
hintStyle127.textContent=`
 #wake127{pointer-events:none;position:absolute;left:50%;top:1%;transform:translateX(-50%);
  font:600 4.35vw/1.15 "Segoe UI",sans-serif;text-align:center;white-space:pre;
  padding:.35em .72em;border:1px solid #65eee9a8;border-radius:1em;
  color:#e4fffd;background:linear-gradient(145deg,#122c40f5,#061a2ef2);
  box-shadow:0 .18em .55em #03172980}
 #wake127[data-mode="talk"]{color:#bcfff9}
 #wake127[data-mode="hunt"]{border-color:#ffce86a3}
 #wake127[data-mode="off"]{color:#b6ccde;border-color:#85b2c45c}
 body.embedded #wake127,#activity:not([hidden])~#wake127{display:none}
`;
document.head.append(hintStyle127);
if(bridge)document.body.append(hint127);
function stance127(stance){
 if(!bridge)return;
 const labels={
   off:['Микрофон выключен','Включить патруль с голосовой активацией'],
   patrol:['Патруль · Скажи «Привет, Астра»','Включить охоту · ходить по экрану'],
   hunt:['Охота · Скажи «Привет, Астра»','Перейти в патруль · стоять справа внизу'],
   talk:['Слушаю. Чтобы вернуться, скажи\n«Перейди в режим патруля»','Перейти в патруль · ждать приветствия']
 };
 if(!Object.hasOwn(labels,stance))return;
 hint127.dataset.mode=patrol.dataset.mode=stance;
 hint127.textContent=labels[stance][0];patrol.title=labels[stance][1];
 patrol.setAttribute('aria-label',patrol.title);
 patrol.setAttribute('aria-pressed',String(stance==='hunt'));
}
stance127('off');
"""


HEADSET = r"""
import {mergeGeometries as merge119} from './BufferGeometryUtils.js';
function headset119(root){
 // Millimetres in normalized GLB space, placed around the scout's neck pivot.
 // Build only on the first live conversation. Batch by finish to keep the
 // number of draw calls independent of the number of decorative details.
 const rig=new T.Group();
 rig.name="Astra.Headset";
 rig.visible=false;
 root.getObjectByName("AstraScout").add(rig);
 const api=window.AstraOverlay;
 api.headset119=false;
 let glow;
 function build(){
   const dark=new T.MeshStandardMaterial({color:0x101833,metalness:.27,roughness:.36});
   const cushion=new T.MeshStandardMaterial({color:0x17142a,roughness:.82});
   const chrome=new T.MeshStandardMaterial({color:0x96a6cf,metalness:.55,roughness:.29});
   const brass=new T.MeshStandardMaterial({color:0xffba57,metalness:.47,roughness:.34});
   glow=new T.MeshBasicMaterial({color:0x4afdf2});
   const batches=new Map();
   function part(mat,g){
     if(!batches.has(mat))batches.set(mat,[]);
     batches.get(mat).push(g);
   }
   function tube(mat,path,r,steps=16){
     part(mat,new T.TubeGeometry(new T.CatmullRomCurve3(path.map(p=>new V(...p))),steps,r,8,false));
   }
   // A narrow double rail over the headdress, leaving both cat ears visible.
   const band=[[-86,890,30],[-78,929,43],[-48,960,53],[0,975,55],[48,960,53],[78,929,43],[86,890,30]];
   tube(dark,band,6.6,32);
   tube(chrome,band.map(([x,y,z])=>[x,y+3,z+4]),2.8,32);
   tube(glow,band.map(([x,y,z])=>[x,y,z+6]),2,32);
   for(const side of [-1,1]){
     const yaw=side*.99;
     const cup=(mat,geo,x=0,y=0,z=0)=>part(mat,geo.translate(x,y,z).rotateY(yaw).translate(side*84,875,29));
     const disk=(mat,r1,r2,z,h)=>cup(mat,new T.CylinderGeometry(r1,r2,h,32).rotateX(Math.PI/2),0,0,z);
     cup(cushion,new T.TorusGeometry(23,8,10,32),0,0,-8);
     disk(dark,30,31,2,13);
     disk(chrome,29,30,9,3);
     disk(dark,24,29,13,6);
     cup(glow,new T.TorusGeometry(21,2.4,8,32),0,0,16);
     disk(dark,15,18,16,3.8);
     // Four-point light on the ear cup and a brass swivel at the headband.
     for(const a of [-1,1])cup(glow,new T.OctahedronGeometry(1).scale(3,10,1.9).rotateZ(a*Math.PI/4),0,0,18);
     cup(brass,new T.CylinderGeometry(8,7,9,18),0,31,0);
   }
   // Boom and microphone sit just outside the cheek. The capsule leaves
   // the lips uncovered while speaking and when Astra turns to the display.
   const boom=[[-93,863,49],[-83,847,64],[-58,839,79],[-30,840,83]];
   tube(chrome,boom,3);
   part(dark,new T.SphereGeometry(1,16,10).scale(11,7,7).translate(-28,840,83));
   part(glow,new T.TorusGeometry(6.7,1.8,6,16).rotateY(Math.PI/2).translate(-29,840,83));
   for(const [mat,parts] of batches){
     const mesh=new T.Mesh(merge119(parts.map(p=>p.index?p.toNonIndexed():p)),mat);
     mesh.scale.setScalar(.001);
     mesh.position.set(0,-.824,-.008);
     rig.add(mesh);
   }
 }
 // The model is a single mesh. Mirror the vertex shader's five spin()
 // rotations in exactly the same order, including expression and breath.
 const X=new V(1,0,0),Y=new V(0,1,0),Z=new V(0,0,1),rot=new Q();
 return (t,sit,alert,voice,e)=>{
   const enabled=api.conversation119===true;
   api.headset119=rig.visible=enabled;
   if(!enabled)return;
   if(!glow)build();
   rig.position.set(0,.824+.003*Math.sin(t*2),.008);
   rig.quaternion.setFromAxisAngle(X,.028*Math.sin(t*1.65)-alert*.19+sit*.15+.018*voice)
     .premultiply(rot.setFromAxisAngle(Y,-.054*Math.sin(t*.95)-alert*.32-sit*.035*Math.sin(t*2.7)))
     .premultiply(rot.setFromAxisAngle(X,e.x))
     .premultiply(rot.setFromAxisAngle(Z,e.y))
     .premultiply(rot.setFromAxisAngle(Y,-e.z));
   glow.color.setRGB(.055+.21*voice,.83+.14*Math.sin(t*3.4),.84+.16*voice);
 };
}
"""
