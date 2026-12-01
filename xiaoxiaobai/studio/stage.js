import * as THREE from 'three';
import {OrbitControls} from 'three/addons/OrbitControls.js';

const quat = q => new THREE.Quaternion(q[1],q[2],q[3],q[0]);
const colors={shell:0xf3f0ef,motor:0x37343e,metal:0xb3a9bd,pi:0x658c75,pcb:0x5a677d,imu:0xa085d6,battery:0x7779af,esp32:0x35313f,speaker:0x45404d,screen:0x1b1926};
export class RobotStage {
  constructor(el){this.el=el;this.joints=new Map();this.props=new Map();this.session=-1;}
  async init(){
    const manifest=await (await fetch('/assets/model/xiaoxiaobai.json')).json();
    const buffer=await (await fetch('/assets/model/'+manifest.bin)).arrayBuffer();
    const renderer=this.renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
    renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
    renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.3;
    this.el.appendChild(renderer.domElement);
    const scene=this.scene=new THREE.Scene();this.camera=new THREE.PerspectiveCamera(32,1,.01,30);
    this.controls=new OrbitControls(this.camera,renderer.domElement);this.controls.enableDamping=true;this.controls.minDistance=.3;this.controls.maxDistance=3;
    this.controls.maxPolarAngle=Math.PI*.49;
    this.home();scene.add(new THREE.HemisphereLight(0xffffff,0x9992b5,2.2));
    const sun=new THREE.DirectionalLight(0xffffff,3);sun.position.set(1,2,1);sun.castShadow=true;
    Object.assign(sun.shadow.camera,{left:-2,right:2,top:2,bottom:-2,near:.1,far:6});sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.0002;scene.add(sun);
    const floor=new THREE.Mesh(new THREE.PlaneGeometry(20,20),new THREE.ShadowMaterial({opacity:.12}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
    const grid=new THREE.GridHelper(10,100,0xd6cfe6,0xe6e1f0);grid.material.transparent=true;grid.material.opacity=.5;grid.position.y=-.0002;scene.add(grid);
    this.root=new THREE.Group();this.root.rotation.x=-Math.PI/2;scene.add(this.root);
    const bodies=manifest.bodies.map(b=>{const outer=new THREE.Group();outer.position.fromArray(b.pos);outer.quaternion.copy(quat(b.quat));return {outer,inner:outer,def:b};});
    for(const j of manifest.joints){const b=bodies[j.body],g=new THREE.Group();g.position.fromArray(j.pos);b.inner.add(g);b.inner=g;this.joints.set(j.name,{g,axis:new THREE.Vector3().fromArray(j.axis).normalize()});g.quaternion.setFromAxisAngle(this.joints.get(j.name).axis,j.neutral);}
    for(const b of bodies)(b.def.parent<0?this.root:bodies[b.def.parent].inner).add(b.outer);
    this.trunk=bodies[0].outer;this.trunk.position.z=manifest.ground_z;
    const geometries=manifest.meshes.map(m=>{
      const q=new Int16Array(buffer,m.position.offset,m.vertices*3),p=new Float32Array(q.length);
      for(let i=0;i<q.length;i++)p[i]=q[i]*m.position.scale[i%3]+m.position.origin[i%3];
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));
      g.setAttribute('normal',new THREE.BufferAttribute(new Int8Array(buffer,m.normal.offset,m.vertices*3),3,true));
      const Index=m.index.type==='uint16'?Uint16Array:Uint32Array;
      g.setIndex(new THREE.BufferAttribute(new Index(buffer,m.index.offset,m.triangles*3),1));return g;
    });
    const materials=Object.fromEntries(Object.entries(colors).map(([k,v])=>[k,new THREE.MeshStandardMaterial({color:v,roughness:.55,metalness:k==='metal'?.5:.03,side:THREE.DoubleSide})]));
    for(const p of manifest.parts){const m=new THREE.Mesh(geometries[p.mesh],materials[p.kind]||materials.shell);if(p.matrix){m.matrixAutoUpdate=false;m.matrix.fromArray(p.matrix);}m.castShadow=true;bodies[p.body].inner.add(m);}
    // A fixed face belongs to the model appearance, not a simulated expression sensor.
    const face=manifest.face,c=document.createElement('canvas');c.width=256;c.height=160;const ctx=c.getContext('2d');ctx.fillStyle='#171522';ctx.fillRect(0,0,256,160);ctx.fillStyle='#c3b4fb';
    for(const x of [78,178]){ctx.beginPath();ctx.ellipse(x,74,16,26,0,0,Math.PI*2);ctx.fill();}ctx.strokeStyle='#c3b4fb';ctx.lineWidth=4;ctx.beginPath();ctx.arc(128,92,15,.2,Math.PI-.2);ctx.stroke();
    const fm=new THREE.Mesh(new THREE.PlaneGeometry(face.size[0]*.92,face.size[1]*.92),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(c),side:THREE.DoubleSide,toneMapped:false}));
    fm.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0,1,0),new THREE.Vector3(0,0,1),new THREE.Vector3(1,0,0)));
    fm.position.set(face.front_x+.0006,face.center[0],face.center[1]);bodies[face.body].inner.add(fm);
    new ResizeObserver(()=>{const w=this.el.clientWidth,h=this.el.clientHeight;renderer.setSize(w,h);this.camera.aspect=w/h;this.camera.updateProjectionMatrix();}).observe(this.el);
    renderer.setAnimationLoop(()=>{this.controls.update();renderer.render(scene,this.camera);});
    document.querySelector('#stageLoading').hidden=true;
  }
  home(){this.controls.target.set(0,.15,0);this.camera.position.set(.70,.35,.45);this.controls.update();}
  update(s){
    if(!this.trunk||!s.root)return;
    this.trunk.position.fromArray(s.root);this.trunk.quaternion.copy(quat(s.root.slice(3)));
    for(const [name,a] of Object.entries(s.joints)){const j=this.joints.get(name);if(j)j.g.quaternion.setFromAxisAngle(j.axis,a);}
    if(s.session!==this.session){for(const p of this.props.values()){this.root.remove(p);p.geometry.dispose();p.material.dispose();}this.props.clear();this.session=s.session;this.home();}
    for(const p of s.props||[]){
      let m=this.props.get(p.name);
      if(!m){let g;if(p.type===6)g=new THREE.BoxGeometry(...p.size.map(x=>x*2));else if(p.type===5){g=new THREE.CylinderGeometry(p.size[0],p.size[0],p.size[1]*2,20);g.rotateX(Math.PI/2);}else if(p.type===2)g=new THREE.SphereGeometry(p.size[0],16,12);else continue;
        m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:new THREE.Color(...p.color.slice(0,3)),roughness:.65}));m.castShadow=true;this.props.set(p.name,m);this.root.add(m);}
      m.position.fromArray(p.pos);const r=p.matrix;m.quaternion.setFromRotationMatrix(new THREE.Matrix4().set(r[0],r[1],r[2],0,r[3],r[4],r[5],0,r[6],r[7],r[8],0,0,0,0,1));
    }
    // Translate the orbit centre along with the robot without overriding user rotation.
    const target=new THREE.Vector3(s.root[0],.15,-s.root[1]),delta=target.sub(this.controls.target);
    this.camera.position.add(delta);this.controls.target.add(delta);
  }
}
