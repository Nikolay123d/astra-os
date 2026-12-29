// Astra OS: independent three.js studio. Local axes +Y up, +Z toward viewer.
 const ivory=shell(0xd0e3f2),silver=shell(0x7794ad),ink=shell(0x101b31);
 const glow=light(0x29dddb);
 // Rounded wraparound worktop, open kneehole and two offset pedestals.
 slab(desk,ivory,0,2.93,.40,5.30,.20,1.96,.09);
 slab(desk,ink,0,2.80,.53,5.18,.11,1.79,.05);
 prism(desk,frost,0,2.84,2.38,4.91,.026,.025);
 for(const side of [-1,1]){
   const x=side*2.08;
   slab(desk,ink,x,1.49,.62,1.01,2.63,1.58,.16);
   slab(desk,silver,x,.19,.68,.85,.16,1.42,.06);
   for(let j=0;j<3;j++){
     const y=.67+.797*j;
     slab(desk,ivory,x,y,2.19,.96,.754,.105,.09);
     slab(desk,ink,x,y+.18,2.30,.45,.063,.01,.03);
   }
   prism(desk,glow,x-side*.49,1.50,2.23,.022,2.22,.04);
 }
 slab(desk,ivory,0,2.33,2.06,3.54,.9,.20,.14);
 slab(desk,ink,0,2.34,2.27,2.08,.54,.055,.16);
 for(const [w,z,m] of [[.205,2.34,frost],[.098,2.36,ink]])prism(desk,m,-.73,2.34,z,w,w,.016).rotation.z=Math.PI/4;
 const bars=new T.Group();bars.name='Activity';desk.add(bars);
 for(let i=0;i<13;i++)prism(bars,i<10?frost:gold,-.42+.101*i,2.34,2.37,.052,.25,.024);
 // Padded high-back chair on a swivel base.
 slab(desk,ink,0,3.56,-1.62,2.34,3.20,.36,.38);
 slab(desk,edge,0,3.59,-1.24,2.11,3.01,.18,.33);
 slab(desk,ink,0,1.96,-1.44,2.42,.26,1.61,.12);
 add(desk,new T.CylinderGeometry(.13,.17,1.45,16),silver,0,1.13,-.65);
 for(let j=0;j<5;j++){
   const a=j*Math.PI*.4;
   prism(desk,silver,.52*Math.sin(a),.40,-.65+.52*Math.cos(a),.115,.11,1.17).rotation.y=a;
   add(desk,new T.CylinderGeometry(.14,.14,.12,16),ink,Math.sin(a),.23,-.65+Math.cos(a)).rotation.z=1.57;
 }
 // Monitor, VESA arm, keyboard and mouse.
 const pc=new T.Group();desk.add(pc);pc.position.set(-1.04,3.04,1.97);pc.rotation.y=-.17;
 prism(pc,ink,0,.043,0,.86,.08,.56);
 prism(pc,silver,0,.33,0,.22,.52,.15);
 slab(pc,ink,0,.89,-.10,1.91,1.13,.19,.10);
 slab(pc,edge,0,.89,.091,1.78,1,.024,.08);
 prism(pc,frost,0,.89,.13,.24,.24,.021).rotation.z=.785;
 prism(pc,ink,0,.89,.15,.117,.117,.021).rotation.z=.785;
 const led=prism(pc,gold,0,.49,.125,1.40,.025,.018);
 prism(desk,ink,.19,3.07,1.14,1.67,.07,.53);
 for(let j=0;j<4;j++)prism(desk,silver,.19,3.117,.97+j*.115,1.56,.034,.072);
 add(desk,new T.SphereGeometry(.19,12,8),ivory,1.32,3.07,1.15).scale.set(.82,.5,1.25);
 slab(desk,ink,2.09,3.80,.8,.69,1.54,1.27,.09);
 slab(desk,edge,2.09,3.80,2.075,.615,1.43,.04,.075);
 for(let j=0;j<2;j++){
    const y=3.45+j*.54;
    add(desk,new T.CircleGeometry(.227,32),obsidian,2.09,y,2.12);
    add(desk,new T.TorusGeometry(.181,.017,5,32),j?gold:frost,2.09,y,2.14);
    add(desk,new T.CircleGeometry(.058,16),silver,2.09,y,2.15);
 }
 prism(desk,glow,2.09,4.34,2.14,.28,.029,.03);
