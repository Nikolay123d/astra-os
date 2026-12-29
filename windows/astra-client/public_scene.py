"""Release the CC BY character independently of the personal-use workstation."""
import hashlib,json,struct
from pathlib import Path
C=Path(__file__).resolve().parent
DIGEST="ec8680584b2af316355051fea85906cf8a74a374bfd97a336bec6f66a5796014"
def emotional_scene(src):
    """Apply additive head and tail gestures to the packaged AstraScout rig."""
    if "astraExpression" in src:
        return src
    def insert(text, old, new):
        if text.count(old)!=1:
            raise ValueError("Check AstraScout animation hooks: "+old)
        return text.replace(old,new)
    if "function scout(" not in src:
        src=insert(src,"const colors={","const colors={happy:0xfece77,playful:0xff9fca,surprised:0xffb16e,sleeping:0x7087cf,")
        return insert(src,"api.setState(s);",'''api.astraExpression=s;
 api.setState(s==="working"?"acting":s==="talking"?"speaking":s);''')
    src=insert(src,"const drive={value:new T.Vector4()}", "const astraExpression={value:new T.Vector4()},target=new T.Vector4();\n const drive={value:new T.Vector4()}")
    src=insert(src,"s.uniforms.uA=drive;", "s.uniforms.uEmotion=astraExpression;s.uniforms.uA=drive;")
    src=insert(src,"uniform vec4 uA,uB;", "uniform vec4 uA,uB,uEmotion;")
    src=insert(src,"v=mix(v,face+vec3", """face.yz=spin(uEmotion.x)*face.yz;
       face.xy=spin(uEmotion.y)*face.xy;
       face.xz=spin(uEmotion.z)*face.xz;
       v=mix(v,face+vec3""")
    src=insert(src,"v.x+=isTail*", "v.y+=isTail*uEmotion.w;\n     v.x+=isTail*")
    return insert(src,"drive.value.set(t,seat,alert,walking);", """drive.value.set(t,seat,alert,walking);
   const mood=window.AstraOverlay.astraExpression||state;
   switch(mood){
    case "happy":target.set(.088*Math.sin(t*7),.06,.025,.025*Math.sin(t*8));break;
    case "surprised":target.set(-.17,.085,.12,.044);break;
    case "playful":target.set(-.012,.145*Math.sin(t*3),.12*Math.cos(t*3),.037*Math.sin(t*7));break;
    case "sleeping":target.set(.24+.025*Math.sin(t*1.3),-.12,-.05,-.036);break;
    case "thinking":target.set(.03,-.085,.095,.006);break;
    case "working":case "acting":target.set(.055,0,-.045,.012);break;
    case "talking":case "speaking":target.set(.08*level,.042*Math.sin(t*2.35),-.035,0);break;
    default:target.set(0,0,0,0);
   }
   target.multiplyScalar((1-.6*walking)*(1-.68*alert));
   astraExpression.value.lerp(target,1-Math.exp(-dt*8));""")

def prepare(web):
    mesh=(C.parent/"astra-incoming"/"astra.glb").read_bytes()
    if hashlib.sha256(mesh).hexdigest()!=DIGEST:raise ValueError("Unexpected character asset")
    meta=json.loads(mesh[20:20+struct.unpack_from("<I",mesh,12)[0]])
    credit=meta["asset"]["extras"]
    if not credit["license"].startswith("CC-BY-4.0") or [n["name"] for n in meta["nodes"]]!=["AstraScout"]:raise ValueError("License or asset mismatch")
    (web/"astra.glb").write_bytes(mesh)
    notice="\n".join([credit["title"],credit["author"],credit["source"],"CC BY 4.0 · https://creativecommons.org/licenses/by/4.0/",
      "Astra OS · сетка упрощена, исходная текстура сохранена. Добавлены анимация и рабочее место на Three.js. Автор исходной модели не связан с приложением."])
    (web/"ASTRA-CREDITS.txt").write_text(notice+"\n","utf8")
    page=web/"index.html"
    html=page.read_text("utf8").replace(' ASTRA OS <i>', ' ASTRA OS <button class="link" id="credits">О модели</button><i>')
    if 'id="credits"' not in html:raise ValueError("Missing credits button")
    page.write_text(html,"utf8")
    js=web/"app.js"
    js.write_text(js.read_text("utf8")+'\n$("credits").onclick=()=>{const p=node("p",'+json.dumps(notice)+');p.style.cssText="white-space:pre-line;overflow-wrap:anywhere;line-height:1.6";modal("3D-модель Астры").append(p)};\n',"utf8")
    p=web/"avatar.js"
    src=p.read_text("utf8")
    a=src.index(" // Narrow writing desk")
    z=src.index(" const note=new T.Group()",a)
    src=src[:a]+(C/"workstation.js").read_text("utf8")+"\n"+src[z:]
    src=src.replace("function station(scene,workplace)","function station(scene)")
    a=src.index(" const workplace=root.")
    z=src.index(" const sun=",a)
    src=src[:a]+" const work=station(scene);\n window.AstraOverlay.station='AstraStudio';\n"+src[z:]
    src=src.replace("lid.rotation.x=-1.52+1.79*smooth(Math.max(0,amount*2-1));","window.AstraOverlay.seated=p===1;")
    src=src.replace("loader.loadAsync('/'+files.model)","loader.loadAsync(new URL(files.model,import.meta.url).href)")
    if any(t in src for t in ("Free3D","DeskPart","lid.rotation","workplace")):raise ValueError("Wrong rig")
    p.write_text(emotional_scene(src),"utf8")
    overlay=web/"overlay.js"
    overlay.write_text(emotional_scene(overlay.read_text("utf8")),"utf8")
