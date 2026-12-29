"""Augment the existing Three.js scout after applying the RC1 loading fix."""
def enhance(web):
    def edit(file, changes):
        path=web/file
        s=path.read_text("utf8")
        for a,b in changes:
            if a not in s:raise RuntimeError("Scene contract: "+a)
            s=s.replace(a,b,1)
        path.write_text(s,"utf8")
    edit("overlay.js",[
        ("new ResizeObserver(resize).observe(stage);","""let sizePending=0;
 new ResizeObserver(()=>{
   if(!sizePending)sizePending=requestAnimationFrame(()=>{sizePending=0;resize();});
 }).observe(stage);"""),
        ("const [s,v,w,d]=String(e.data).split(' ');","""const [s,v,w,d]=String(e.data).split(' ');
 if(s==='scene113'){
    api.panel=v;api.eco=w==='eco';return;
 }"""),
        ("Math.min(1,devicePixelRatio,760/h)","Math.min(window.parent!==window?1.38:1,Math.max(1,devicePixelRatio),850/h)"),
        ("camera.top=Math.max(4.65,3.28*h/w)","camera.top=window.parent===window?Math.max(4.65,3.28*h/w):Math.max(4.48,2.78*h/w)"),
        ("ms-prev<(walking","ms-prev<(api.eco?120:walking"),
        ("if(ready && (document.hidden","if(ready && ((window.parent!==window && window.frameElement && getComputedStyle(window.frameElement).visibility==='hidden')||document.hidden"),
    ])
    edit("avatar.js",[
        # Keep the existing workstation meshes, rig and animation. Only the
        # smoked glass and the light spill retain translucency when seated.
        ("const ivory=shell(0xd0e3f2),silver=shell(0x7794ad),ink=shell(0x101b31);","""const ivory=new T.MeshStandardMaterial({color:0x073541,metalness:.42,roughness:.19,emissive:0x01202a});
 const silver=shell(0x377384),ink=shell(0x061625);
 const glass=ivory.clone();glass.userData.deskAlpha=.84;
 const spill=light(0x00ffe5);spill.userData.deskAlpha=.22;
 edge.color.setHex(0x0c4051);"""),
        ("slab(desk,ivory,0,2.93,","slab(desk,glass,0,2.93,"),
        ("prism(desk,frost,0,2.84,2.38,4.91,.026,.025);","""prism(desk,spill,0,2.93,2.37,5.23,.155,.012);
 prism(desk,frost,0,2.96,2.39,5.21,.042,.016);
 prism(desk,glow,0,2.84,2.38,4.91,.026,.025);"""),
        ("slab(desk,ink,x,y+.18,2.30,.45,.063,.01,.03);","slab(desk,glow,x,y+.18,2.30,.45,.035,.01,.016);"),
        ("slab(desk,ivory,0,2.33,","slab(desk,glass,0,2.33,"),
        ("m.opacity=alpha;","m.opacity=alpha*(m.userData.deskAlpha||1);"),
        ("if(m.transparent!==(alpha<1)){m.transparent=alpha<1;","if(m.transparent!==(m.opacity<1)){m.transparent=m.opacity<1;"),
        ("0xffeed9,2.06","0xffeed9,2.46"),
        ("0x84e8ff,2.6","0x91ceff,3.8"),
        ("0xa9a5df,1.52","0xb6afff,1.9"),
        ("const work=station(scene);","""const work=station(scene);
 const charm=new T.Group();
 scene.add(charm);
 const tint=new T.MeshBasicMaterial({color:0x55ffe5,transparent:true,opacity:.38});
 const crystal=new T.Mesh(new T.BoxGeometry(.78,.78,.78),tint);
 crystal.add(new T.LineSegments(new T.EdgesGeometry(crystal.geometry),new T.LineBasicMaterial({color:0xd9ffff})));
 charm.add(crystal);
 const tag=document.createElement('canvas');tag.width=tag.height=256;
 const pen=tag.getContext('2d'),texture=new T.CanvasTexture(tag);
 const sign=new T.Sprite(new T.SpriteMaterial({map:texture,transparent:true,depthTest:false}));
 sign.scale.setScalar(1.48);sign.renderOrder=10;charm.add(sign);
 let lastIcon='';
 function accessory(k,t){
   const glyph={memory:'♡',planner:'▦',settings:'♫',tools:'♞',models:'cube'}[k]||'';
   charm.visible=!!glyph;
   if(!glyph)return;
   crystal.visible=glyph==='cube';sign.visible=!crystal.visible;
   charm.position.set(-1.85,4.23+Math.sin(t*2)*.10,1.9);crystal.rotation.set(.54,t*.6,.14);
   if(lastIcon===glyph)return;
   lastIcon=glyph;pen.clearRect(0,0,256,256);pen.font='152px Segoe UI Symbol';pen.textAlign='center';pen.textBaseline='middle';
   pen.fillStyle='#bcffff';pen.shadowColor='#12ffe6';pen.shadowBlur=24;pen.fillText(glyph,128,128);texture.needsUpdate=true;
 }"""),
        ("const [seat,alert]=work","accessory(window.AstraOverlay.panel,t);\n   const [seat,alert]=work"),
        ("vec3 face=q-vec3(.0,.824,.008);","""vec3 face=q-vec3(.0,.824,.008);
       float ear=smoothstep(.911,.978,h)*smoothstep(.024,.068,abs(q.x));
       face.x+=ear*side*.006*sin(time*3.1+side);
       float front=smoothstep(.032,.067,q.z);
       float lip=(1.-smoothstep(.013,.029,abs(q.x)))*(1.-smoothstep(.002,.012,abs(h-.836)))*front;
       face.y+=lip*voice*clamp((h-.836)*.8,-.003,.003);
       float blink=pow(max(0.,cos(time*1.52)),420.);
       face.y-=blink*(h-.866)*.86*front*(1.-smoothstep(.005,.014,abs(h-.866)));""")
    ])
    css=web/'overlay.css'
    with css.open('a',encoding='utf8') as f:f.write("""\n#stage.astra-loading::before{content:'✦';color:#6effeb;line-height:1;font-size:min(12vw,48px);text-align:center;border:0;box-shadow:none;text-shadow:0 0 16px #2ce3ff}\n""")

