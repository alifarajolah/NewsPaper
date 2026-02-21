// NewsSphere 3D background: "Newsroom Globe" (Three.js) + 2D fallback.
// طراحی شده تا حس «خبر در حال پخش زنده» بدهد: کره‌ی زمین + سیگنال‌ها + رینگ تیکر.
(function(){
  const canvas = document.getElementById('bg3d');
  if(!canvas) return;

  const prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isHype = () => document.body.classList.contains('hype') && !prefersReduced;
  const isFocus = () => document.body.classList.contains('focus') || prefersReduced;

  function fitCanvas2D(){
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.floor(window.innerWidth * dpr);
    canvas.height = Math.floor(window.innerHeight * dpr);
    canvas.style.width = window.innerWidth + 'px';
    canvas.style.height = window.innerHeight + 'px';
    return dpr;
  }

  function fallback2D(){
    const ctx = canvas.getContext('2d');
    if(!ctx) return;

    let dpr = fitCanvas2D();
    window.addEventListener('resize', () => { dpr = fitCanvas2D(); }, {passive:true});

    const mouse = {x:0, y:0};
    window.addEventListener('mousemove', (e) => {
      mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
      mouse.y = (e.clientY / window.innerHeight) * 2 - 1;
    }, {passive:true});

    const arcs = Array.from({length: 22}, () => ({
      a: Math.random()*Math.PI*2,
      b: Math.random()*Math.PI*2,
      h: 0.35 + Math.random()*0.55,
      sp: 0.25 + Math.random()*0.45
    }));

    let t = 0;
    function draw(){
      t += isFocus() ? 0.005 : (isHype() ? 0.012 : 0.008);
      const w = canvas.width, h = canvas.height;

      ctx.clearRect(0,0,w,h);

      // Subtle vignette
      const grd = ctx.createRadialGradient(w*0.5, h*0.4, 20*dpr, w*0.5, h*0.5, Math.max(w,h)*0.6);
      grd.addColorStop(0, 'rgba(0,212,255,0.06)');
      grd.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = grd;
      ctx.fillRect(0,0,w,h);

      const cx = w*0.72 + mouse.x*22*dpr;
      const cy = h*0.38 + mouse.y*16*dpr;
      const R  = Math.min(w,h)*0.19;

      // Globe
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(t*0.5);
      ctx.globalAlpha = 0.55;

      ctx.beginPath();
      ctx.arc(0,0,R,0,Math.PI*2);
      ctx.strokeStyle = 'rgba(255,255,255,0.10)';
      ctx.lineWidth = 1*dpr;
      ctx.stroke();

      // Lat/Long
      ctx.globalAlpha = 0.22;
      for(let i=1;i<=5;i++){
        const rr = (i/6)*R;
        ctx.beginPath();
        ctx.arc(0,0,rr,0,Math.PI*2);
        ctx.stroke();
      }
      for(let i=0;i<10;i++){
        ctx.beginPath();
        ctx.ellipse(0,0,R, R*0.42, (i/10)*Math.PI, 0, Math.PI*2);
        ctx.stroke();
      }

      // Arcs (signals)
      ctx.globalAlpha = isHype() ? 0.36 : 0.26;
      ctx.strokeStyle = 'rgba(0,212,255,0.35)';
      ctx.lineWidth = 1.3*dpr;
      arcs.forEach((a, idx) => {
        const ph = (t*a.sp + idx) % (Math.PI*2);
        const x1 = Math.cos(a.a + ph) * R*0.95;
        const y1 = Math.sin(a.a + ph) * R*0.55;
        const x2 = Math.cos(a.b - ph) * R*0.95;
        const y2 = Math.sin(a.b - ph) * R*0.55;
        const mx = (x1+x2)*0.5;
        const my = (y1+y2)*0.5 - R*a.h;
        ctx.beginPath();
        ctx.moveTo(x1,y1);
        ctx.quadraticCurveTo(mx,my,x2,y2);
        ctx.stroke();
      });

      // Ticker ring
      ctx.globalAlpha = 0.20;
      ctx.strokeStyle = 'rgba(124,92,255,0.30)';
      ctx.lineWidth = 2.2*dpr;
      ctx.beginPath();
      ctx.arc(0,0,R*1.25, t*0.8, t*0.8 + Math.PI*1.6);
      ctx.stroke();

      ctx.restore();

      requestAnimationFrame(draw);
    }
    draw();
  }

  if(!window.THREE){
    fallback2D();
    return;
  }

  const THREE = window.THREE;
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.setSize(window.innerWidth, window.innerHeight, false);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, window.innerWidth / window.innerHeight, 0.1, 200);
  camera.position.set(0, 0, 10);

  const root = new THREE.Group();
  scene.add(root);

  // Lights (studio)
  const amb = new THREE.AmbientLight(0xffffff, 0.6);
  const key = new THREE.DirectionalLight(0xffffff, 0.85);
  key.position.set(6, 8, 10);
  const rim = new THREE.DirectionalLight(0x00d4ff, 0.55);
  rim.position.set(-10, -2, -6);
  scene.add(amb, key, rim);

  // Globe core (a subtle shaded sphere)
  const globeGeo = new THREE.SphereGeometry(2.55, 48, 48);
  const globeMat = new THREE.MeshPhongMaterial({
    color: 0x0b2a4f,
    emissive: 0x06101d,
    shininess: 60,
    specular: 0x2aa7ff,
    transparent: true,
    opacity: 0.85
  });
  const globe = new THREE.Mesh(globeGeo, globeMat);
  root.add(globe);

  // Wire overlay
  const wire = new THREE.Mesh(
    new THREE.SphereGeometry(2.58, 24, 24),
    new THREE.MeshBasicMaterial({ color: 0xffffff, wireframe: true, transparent: true, opacity: 0.08 })
  );
  root.add(wire);

  // Points on surface (cities/data)
  function makeSurfacePoints(n=1200){
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(n*3);
    for(let i=0;i<n;i++){
      const u = Math.random();
      const v = Math.random();
      const theta = 2*Math.PI*u;
      const phi = Math.acos(2*v-1);
      const r = 2.62 + (Math.random()*0.05);
      pos[i*3+0] = r * Math.sin(phi) * Math.cos(theta);
      pos[i*3+1] = r * Math.sin(phi) * Math.sin(theta);
      pos[i*3+2] = r * Math.cos(phi);
    }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const m = new THREE.PointsMaterial({
      color: 0xffffff,
      size: 0.017,
      transparent: true,
      opacity: 0.55
    });
    return new THREE.Points(g,m);
  }
  const surfacePoints = makeSurfacePoints();
  root.add(surfacePoints);

  // Latitude/Longitude rings
  function makeRings(){
    const grp = new THREE.Group();
    const mat = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.06 });
    // lat rings
    for(let i=1;i<=5;i++){
      const rr = (i/6)*2.62;
      const geo = new THREE.BufferGeometry();
      const pts = [];
      for(let k=0;k<=128;k++){
        const a = (k/128)*Math.PI*2;
        pts.push(new THREE.Vector3(Math.cos(a)*rr, 0, Math.sin(a)*rr));
      }
      geo.setFromPoints(pts);
      const line = new THREE.Line(geo, mat);
      line.rotation.x = (i*0.26);
      grp.add(line);
    }
    // long rings
    for(let i=0;i<10;i++){
      const geo = new THREE.BufferGeometry();
      const pts = [];
      for(let k=0;k<=128;k++){
        const a = (k/128)*Math.PI*2;
        pts.push(new THREE.Vector3(Math.cos(a)*2.62, Math.sin(a)*2.62, 0));
      }
      geo.setFromPoints(pts);
      const line = new THREE.Line(geo, mat);
      line.rotation.y = (i/10)*Math.PI;
      grp.add(line);
    }
    return grp;
  }
  const rings = makeRings();
  root.add(rings);

  // Data arcs (signals)
  function randPointOnSphere(r=2.62){
    const u = Math.random();
    const v = Math.random();
    const theta = 2*Math.PI*u;
    const phi = Math.acos(2*v-1);
    return new THREE.Vector3(
      r * Math.sin(phi) * Math.cos(theta),
      r * Math.sin(phi) * Math.sin(theta),
      r * Math.cos(phi)
    );
  }

  function arcCurve(a, b, height=1.8){
    const mid = a.clone().add(b).multiplyScalar(0.5);
    const boost = mid.clone().normalize().multiplyScalar(height);
    const control = mid.add(boost);
    return new THREE.QuadraticBezierCurve3(a, control, b);
  }

  function makeArcs(count){
    const grp = new THREE.Group();
    const mat = new THREE.LineBasicMaterial({ color: 0x00d4ff, transparent:true, opacity: 0.22 });
    for(let i=0;i<count;i++){
      const a = randPointOnSphere();
      const b = randPointOnSphere();
      const curve = arcCurve(a,b, 1.2 + Math.random()*1.8);
      const pts = curve.getPoints(60);
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      const line = new THREE.Line(geo, mat);
      line.userData = { phase: Math.random()*Math.PI*2, speed: 0.4 + Math.random()*0.6 };
      grp.add(line);
    }
    return grp;
  }

  let arcs = makeArcs(isHype() ? 70 : 38);
  root.add(arcs);

  // Ticker ring around the globe
  const torus = new THREE.Mesh(
    new THREE.TorusGeometry(3.35, 0.06, 10, 96),
    new THREE.MeshBasicMaterial({ color: 0x7c5cff, transparent:true, opacity: 0.10, wireframe: true })
  );
  torus.rotation.x = Math.PI * 0.46;
  root.add(torus);

  // Starfield (news particles in space)
  function makeStarfield(n=900){
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(n*3);
    for(let i=0;i<n;i++){
      const r = 9 + Math.random()*18;
      const theta = Math.random()*Math.PI*2;
      const phi = Math.acos(2*Math.random()-1);
      pos[i*3+0] = r * Math.sin(phi) * Math.cos(theta);
      pos[i*3+1] = r * Math.sin(phi) * Math.sin(theta);
      pos[i*3+2] = r * Math.cos(phi);
    }
    g.setAttribute('position', new THREE.BufferAttribute(pos,3));
    const m = new THREE.PointsMaterial({ color: 0xffffff, size: 0.012, transparent:true, opacity: 0.22 });
    const p = new THREE.Points(g,m);
    return p;
  }
  const stars = makeStarfield();
  root.add(stars);

  // Parallax
  const mouse = {x:0, y:0};
  window.addEventListener('mousemove', (e) => {
    mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
    mouse.y = (e.clientY / window.innerHeight) * 2 - 1;
  }, {passive:true});

  function onResize(){
    renderer.setSize(window.innerWidth, window.innerHeight, false);
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
  }
  window.addEventListener('resize', onResize, {passive:true});

  // React to mode changes (rebuild arcs density)
  window.addEventListener('ns-mode-change', () => {
    // Focus mode: dim & slow
    const focus = isFocus();
    globeMat.opacity = focus ? 0.78 : 0.85;
    surfacePoints.material.opacity = focus ? 0.40 : 0.55;
    stars.material.opacity = focus ? 0.12 : 0.22;

    // Hype mode: more arcs
    const want = isHype() ? 70 : 38;
    if(arcs.children.length !== want){
      root.remove(arcs);
      arcs.traverse(obj => {
        if(obj.geometry) obj.geometry.dispose();
      });
      arcs = makeArcs(want);
      root.add(arcs);
    }
  });

  let t = 0;
  function animate(){
    const focus = isFocus();
    const hype = isHype();

    const base = focus ? 0.0028 : (hype ? 0.0088 : 0.0062);
    t += base;

    root.rotation.y = t * 0.55 + mouse.x * 0.12;
    root.rotation.x = t * 0.18 + mouse.y * 0.08;

    // arc shimmer
    arcs.children.forEach((ln) => {
      const ph = ln.userData.phase || 0;
      const sp = ln.userData.speed || 0.6;
      ln.material.opacity = (hype ? 0.30 : 0.22) * (0.55 + 0.45*Math.sin(t*sp + ph));
    });

    torus.rotation.z = -t * 0.8;

    // If focus mode: keep motion minimal
    if(focus){
      rings.rotation.y = t * 0.20;
      stars.rotation.y = -t * 0.04;
    }else{
      rings.rotation.y = t * 0.35;
      stars.rotation.y = -t * 0.12;
    }

    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  animate();
})();
