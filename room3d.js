// Real-time 60fps Three.js 3D Studio Room for AI Creator Room
(function () {
  if (typeof THREE === 'undefined') return;

  const container = document.getElementById('room3dMount');
  const overlayLayer = document.getElementById('room3dOverlay');
  if (!container || !overlayLayer) return;

  // Test WebGL support gracefully
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  } catch (e) {
    console.warn('WebGL unavailable, keeping 2.5D fallback:', e);
    return;
  }

  // Hide 2.5D fallback once WebGL is ready
  const fallbackRoom = document.getElementById('room2dFallback');
  if (fallbackRoom) fallbackRoom.style.display = 'none';
  container.style.display = 'block';
  overlayLayer.style.display = 'block';

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0f1420);
  scene.fog = new THREE.FogExp2(0x0f1420, 0.022);

  const camera = new THREE.PerspectiveCamera(42, container.clientWidth / Math.max(1, container.clientHeight), 0.1, 100);
  const defaultCamPos = new THREE.Vector3(0, 8.6, 12.6);
  const defaultTarget = new THREE.Vector3(0, 1.0, -0.5);
  camera.position.copy(defaultCamPos);
  camera.lookAt(defaultTarget);

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth, Math.max(1, container.clientHeight));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  container.appendChild(renderer.domElement);

  // Subtle camera orbit via pointer drag
  let isDragging = false;
  let prevX = 0;
  let prevY = 0;
  let camAngleY = 0;
  let camAngleX = 0.56;
  let camDist = 14.8;

  function updateCameraOrbit() {
    const x = Math.sin(camAngleY) * Math.cos(camAngleX) * camDist;
    const y = Math.sin(camAngleX) * camDist + 1.2;
    const z = Math.cos(camAngleY) * Math.cos(camAngleX) * camDist;
    camera.position.set(x, y, z);
    camera.lookAt(defaultTarget);
  }
  updateCameraOrbit();

  renderer.domElement.addEventListener('pointerdown', (e) => {
    isDragging = true;
    prevX = e.clientX;
    prevY = e.clientY;
  });
  window.addEventListener('pointerup', () => { isDragging = false; });
  window.addEventListener('pointermove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - prevX;
    const dy = e.clientY - prevY;
    prevX = e.clientX;
    prevY = e.clientY;
    camAngleY = Math.max(-0.55, Math.min(0.55, camAngleY - dx * 0.004));
    camAngleX = Math.max(0.28, Math.min(1.05, camAngleX + dy * 0.004));
    updateCameraOrbit();
  });

  const resetBtn = document.getElementById('resetCam3dBtn');
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      camAngleY = 0;
      camAngleX = 0.56;
      camDist = 14.8;
      updateCameraOrbit();
    });
  }

  // Procedural Oak Parquet Floor Texture
  function createParquetTexture() {
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 512;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#8b5a2b';
    ctx.fillRect(0, 0, 512, 512);
    const plankW = 128;
    const plankH = 32;
    const tones = ['#966233', '#7f5025', '#a36e3b', '#87562a', '#734720'];
    for (let y = 0; y < 512; y += plankH) {
      const offset = ((y / plankH) % 2) * (plankW / 2);
      for (let x = -plankW; x < 512 + plankW; x += plankW) {
        ctx.fillStyle = tones[Math.abs((x + y) / 32) % tones.length];
        ctx.fillRect(x + offset + 1, y + 1, plankW - 2, plankH - 2);
        // Subtle wood grain lines
        ctx.fillStyle = 'rgba(40, 20, 5, 0.14)';
        ctx.fillRect(x + offset + 6, y + 9, plankW - 14, 1);
        ctx.fillRect(x + offset + 12, y + 20, plankW - 22, 1);
      }
    }
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(5, 5);
    return tex;
  }

  // Lighting Setup (Natural Warm Studio Lighting + Real Shadows)
  const hemiLight = new THREE.HemisphereLight(0xffe8c2, 0x1e293b, 0.75);
  scene.add(hemiLight);

  const mainDirLight = new THREE.DirectionalLight(0xfff1d6, 1.05);
  mainDirLight.position.set(4, 13, 8);
  mainDirLight.castShadow = true;
  mainDirLight.shadow.mapSize.width = 2048;
  mainDirLight.shadow.mapSize.height = 2048;
  mainDirLight.shadow.camera.near = 1;
  mainDirLight.shadow.camera.far = 35;
  mainDirLight.shadow.camera.left = -12;
  mainDirLight.shadow.camera.right = 12;
  mainDirLight.shadow.camera.top = 12;
  mainDirLight.shadow.camera.bottom = -12;
  mainDirLight.shadow.bias = -0.0005;
  scene.add(mainDirLight);

  // Floor (3D Parquet)
  const floorGeo = new THREE.PlaneGeometry(24, 20);
  const floorMat = new THREE.MeshStandardMaterial({
    map: createParquetTexture(),
    roughness: 0.42,
    metalness: 0.08
  });
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  // Back & Side Walls
  const wallMat = new THREE.MeshStandardMaterial({ color: 0x1e2638, roughness: 0.85 });
  const backWall = new THREE.Mesh(new THREE.BoxGeometry(24, 7.5, 0.4), wallMat);
  backWall.position.set(0, 3.75, -7.8);
  backWall.receiveShadow = true;
  scene.add(backWall);

  // Decorative Wood Slats on Back Wall
  const slatMat = new THREE.MeshStandardMaterial({ color: 0x5c3a1e, roughness: 0.65 });
  for (let sx = -10.5; sx <= 10.5; sx += 0.7) {
    const slat = new THREE.Mesh(new THREE.BoxGeometry(0.14, 7.2, 0.08), slatMat);
    slat.position.set(sx, 3.6, -7.56);
    scene.add(slat);
  }

  // Goal Board on Back Wall
  const boardFrame = new THREE.Mesh(
    new THREE.BoxGeometry(6.8, 2.2, 0.14),
    new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.4, metalness: 0.2 })
  );
  boardFrame.position.set(0, 4.1, -7.45);
  scene.add(boardFrame);

  // 3 Hanging Ceiling Pendant Lamps with Real Light Cones
  [-5.2, 0, 5.2].forEach((lx) => {
    const cord = new THREE.Mesh(
      new THREE.CylinderGeometry(0.025, 0.025, 2.2, 8),
      new THREE.MeshStandardMaterial({ color: 0x111827 })
    );
    cord.position.set(lx, 7.3, -1.5);
    scene.add(cord);

    const shade = new THREE.Mesh(
      new THREE.ConeGeometry(0.55, 0.42, 24, 1, true),
      new THREE.MeshStandardMaterial({ color: 0x1f2937, metalness: 0.6, roughness: 0.3, side: THREE.DoubleSide })
    );
    shade.position.set(lx, 6.1, -1.5);
    scene.add(shade);

    const bulb = new THREE.Mesh(
      new THREE.SphereGeometry(0.16, 16, 16),
      new THREE.MeshBasicMaterial({ color: 0xfff3b0 })
    );
    bulb.position.set(lx, 5.95, -1.5);
    scene.add(bulb);

    const pLight = new THREE.PointLight(0xffdf9e, 1.4, 14, 1.6);
    pLight.position.set(lx, 5.7, -1.5);
    scene.add(pLight);

    const coneGeo = new THREE.ConeGeometry(2.8, 5.8, 24, 1, true);
    const coneMat = new THREE.MeshBasicMaterial({
      color: 0xfef08a,
      transparent: true,
      opacity: 0.045,
      side: THREE.DoubleSide,
      depthWrite: false
    });
    const lightCone = new THREE.Mesh(coneGeo, coneMat);
    lightCone.position.set(lx, 3.0, -1.5);
    scene.add(lightCone);
  });

  // Materials cache
  const metalLegMat = new THREE.MeshStandardMaterial({ color: 0x1f2937, metalness: 0.75, roughness: 0.3 });
  const oakTopMat = new THREE.MeshStandardMaterial({ color: 0xd4a373, roughness: 0.45, metalness: 0.05 });
  const walnutTopMat = new THREE.MeshStandardMaterial({ color: 0x6b4226, roughness: 0.38, metalness: 0.1 });
  const chairMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.6 });

  const agentMeshes = new Map(); // id -> { group, rightArm, leftArm, head, lampGlow, worldPos }

  function build3DStation(agent, x, z, facingFront = true, isExec = false) {
    const group = new THREE.Group();
    group.position.set(x, 0, z);
    if (!facingFront) {
      group.rotation.y = Math.PI;
    }

    const deskW = isExec ? 2.5 : 1.95;
    const deskD = isExec ? 1.05 : 0.88;
    const deskH = 0.82;
    const topMat = isExec ? walnutTopMat : oakTopMat;

    // 4 Real 3D Desk Legs!
    const legGeo = new THREE.CylinderGeometry(0.04, 0.035, deskH, 12);
    [
      [-deskW / 2 + 0.1, -deskD / 2 + 0.1],
      [deskW / 2 - 0.1, -deskD / 2 + 0.1],
      [-deskW / 2 + 0.1, deskD / 2 - 0.1],
      [deskW / 2 - 0.1, deskD / 2 - 0.1]
    ].forEach(([lx, lz]) => {
      const leg = new THREE.Mesh(legGeo, metalLegMat);
      leg.position.set(lx, deskH / 2, lz);
      leg.castShadow = true;
      leg.receiveShadow = true;
      group.add(leg);
    });

    // Desk Top
    const deskTop = new THREE.Mesh(new THREE.BoxGeometry(deskW, 0.08, deskD), topMat);
    deskTop.position.set(0, deskH, 0.25);
    deskTop.castShadow = true;
    deskTop.receiveShadow = true;
    group.add(deskTop);

    // Sleek Laptop on Desk
    const laptopBase = new THREE.Mesh(
      new THREE.BoxGeometry(0.56, 0.03, 0.36),
      new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.7, roughness: 0.25 })
    );
    laptopBase.position.set(0, deskH + 0.055, 0.22);
    group.add(laptopBase);

    const laptopLid = new THREE.Mesh(
      new THREE.BoxGeometry(0.56, 0.34, 0.025),
      new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.75, roughness: 0.2 })
    );
    laptopLid.position.set(0, deskH + 0.21, 0.39);
    laptopLid.rotation.x = -0.2;
    laptopLid.castShadow = true;
    group.add(laptopLid);

    // Glowing Accent Logo on Laptop Lid
    const agentColor = new THREE.Color(agent.color || '#38bdf8');
    const logoDot = new THREE.Mesh(
      new THREE.SphereGeometry(0.035, 12, 12),
      new THREE.MeshBasicMaterial({ color: agentColor })
    );
    logoDot.position.set(0, deskH + 0.22, 0.41);
    group.add(logoDot);

    // Mini 3D Desk Lamp
    const lampStem = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.32, 8), metalLegMat);
    lampStem.position.set(deskW / 2 - 0.22, deskH + 0.2, 0.25);
    group.add(lampStem);

    const lampHead = new THREE.Mesh(
      new THREE.ConeGeometry(0.12, 0.14, 16),
      new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.5 })
    );
    lampHead.position.set(deskW / 2 - 0.26, deskH + 0.36, 0.25);
    lampHead.rotation.z = 0.4;
    group.add(lampHead);

    const lampGlow = new THREE.Mesh(
      new THREE.SphereGeometry(0.055, 12, 12),
      new THREE.MeshBasicMaterial({ color: 0xfef08a })
    );
    lampGlow.position.set(deskW / 2 - 0.28, deskH + 0.31, 0.25);
    group.add(lampGlow);

    // 3D Ergonomic Chair behind desk
    const chairSeat = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.08, 0.56), chairMat);
    chairSeat.position.set(0, 0.5, -0.35);
    chairSeat.castShadow = true;
    group.add(chairSeat);

    const chairStem = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.48, 10), metalLegMat);
    chairStem.position.set(0, 0.25, -0.35);
    group.add(chairStem);

    const chairBack = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.68, 0.08), chairMat);
    chairBack.position.set(0, 0.88, -0.62);
    chairBack.castShadow = true;
    group.add(chairBack);

    // 3D Articulated Character sitting in chair
    const charGroup = new THREE.Group();
    charGroup.position.set(0, 0.56, -0.35);

    const shirtMat = new THREE.MeshStandardMaterial({ color: agent.shirt || '#0284c7', roughness: 0.65 });
    const skinMat = new THREE.MeshStandardMaterial({ color: agent.skin || '#f5cba7', roughness: 0.55 });
    const hairMat = new THREE.MeshStandardMaterial({ color: agent.hair || '#1e293b', roughness: 0.7 });

    // Torso
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.26, 0.56, 16), shirtMat);
    torso.position.y = 0.28;
    torso.castShadow = true;
    charGroup.add(torso);

    // Head Group
    const head = new THREE.Group();
    head.position.y = 0.74;

    const skull = new THREE.Mesh(new THREE.SphereGeometry(0.24, 24, 24), skinMat);
    skull.castShadow = true;
    head.add(skull);

    // Hair Cap
    const hair = new THREE.Mesh(
      new THREE.SphereGeometry(0.25, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.52),
      hairMat
    );
    hair.rotation.x = -0.2;
    head.add(hair);

    // Eyes (facing +Z toward the manager!)
    const eyeMat = new THREE.MeshBasicMaterial({ color: 0x0f172a });
    const leftEye = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 10), eyeMat);
    leftEye.position.set(-0.085, 0.02, 0.22);
    const rightEye = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 10), eyeMat);
    rightEye.position.set(0.085, 0.02, 0.22);
    head.add(leftEye, rightEye);

    charGroup.add(head);

    // Left Arm (pivots from shoulder)
    const leftArm = new THREE.Group();
    leftArm.position.set(-0.28, 0.48, 0);
    const leftSleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.42, 12), shirtMat);
    leftSleeve.position.set(0, -0.16, 0.14);
    leftSleeve.rotation.x = -0.9;
    leftSleeve.castShadow = true;
    leftArm.add(leftSleeve);
    const leftHand = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), skinMat);
    leftHand.position.set(0, -0.28, 0.34);
    leftArm.add(leftHand);
    charGroup.add(leftArm);

    // Right Arm (raises high when requesting Allow!)
    const rightArm = new THREE.Group();
    rightArm.position.set(0.28, 0.48, 0);
    const rightSleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.42, 12), shirtMat);
    rightSleeve.position.set(0, -0.16, 0.14);
    rightSleeve.rotation.x = -0.9;
    rightSleeve.castShadow = true;
    rightArm.add(rightSleeve);
    const rightHand = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), skinMat);
    rightHand.position.set(0, -0.28, 0.34);
    rightArm.add(rightHand);
    charGroup.add(rightArm);

    group.add(charGroup);
    scene.add(group);

    return {
      group,
      head,
      leftArm,
      rightArm,
      lampGlow,
      anchorLocal: new THREE.Vector3(0, 1.85, 0)
    };
  }

  let currentAgentsData = [];

  window.sync3DRoom = function (agents, selectedId) {
    currentAgentsData = agents || [];
    const employees = currentAgentsData.filter(a => a.id !== 'deputy');
    const ceo = currentAgentsData.find(a => a.id === 'deputy');

    // Clear removed or build new
    const neededIds = new Set(currentAgentsData.map(a => a.id));
    for (const [id, obj] of agentMeshes.entries()) {
      if (!neededIds.has(id)) {
        scene.remove(obj.group);
        agentMeshes.delete(id);
      }
    }

    // Position employees in neat rows facing camera (+Z)
    const cols = 4;
    employees.forEach((agent, idx) => {
      const row = Math.floor(idx / cols);
      const col = idx % cols;
      const rowCount = Math.min(cols, employees.length - row * cols);
      const x = (col - (rowCount - 1) / 2) * 3.1;
      const z = -4.8 + row * 2.75;

      if (!agentMeshes.has(agent.id)) {
        agentMeshes.set(agent.id, build3DStation(agent, x, z, true, false));
      } else {
        agentMeshes.get(agent.id).group.position.set(x, 0, z);
      }
    });

    // Position CEO opposite-facing at the front!
    if (ceo) {
      if (!agentMeshes.has(ceo.id)) {
        agentMeshes.set(ceo.id, build3DStation(ceo, -2.2, 4.1, false, true));
      } else {
        agentMeshes.get(ceo.id).group.position.set(-2.2, 0, 4.1);
      }
    }

    // Update 2D projected overlay labels
    renderOverlayLabels(selectedId);
  };

  const labelEls = new Map();
  function renderOverlayLabels(selectedId) {
    const activeIds = new Set(currentAgentsData.map(a => a.id));
    for (const [id, el] of labelEls.entries()) {
      if (!activeIds.has(id)) {
        el.remove();
        labelEls.delete(id);
      }
    }

    currentAgentsData.forEach(agent => {
      let el = labelEls.get(agent.id);
      if (!el) {
        el = document.createElement('div');
        el.className = 'r3d-tag';
        overlayLayer.appendChild(el);
        labelEls.set(agent.id, el);
      }

      const isReq = agent.status === 'requesting';
      const isSelected = agent.id === selectedId;
      el.className = `r3d-tag ${isReq ? 'is-req' : ''} ${isSelected ? 'is-selected' : ''}`;
      el.style.setProperty('--agent-color', agent.color || '#38bdf8');
      el.innerHTML = `
        <div class="r3d-pill" data-select-3d="${agent.id}">
          <span>${agent.prop} ${agent.name.split(' ')[0]}</span>
          <span class="r3d-lv">Lv.${agent.level || 1}</span>
        </div>
        <div class="r3d-btns">
          <button data-chat-agent="${agent.id}" title="چت مستقیم">💬</button>
          ${(agent.isLiveReporter || agent.id === 'live_reporter')
            ? `<button data-speak-agent="${agent.id}" title="پخش صوتی">🔊</button>`
            : ''}
          ${isReq
            ? `<button class="r3d-allow" data-action="allow" data-id="${agent.id}">✓ Allow</button>`
            : ''}
        </div>
      `;
    });
  }

  function updateOverlayPositions() {
    const w = container.clientWidth;
    const h = container.clientHeight;
    const tmp = new THREE.Vector3();

    currentAgentsData.forEach(agent => {
      const meshObj = agentMeshes.get(agent.id);
      const el = labelEls.get(agent.id);
      if (!meshObj || !el) return;

      tmp.copy(meshObj.anchorLocal).applyMatrix4(meshObj.group.matrixWorld);
      tmp.project(camera);
      if (tmp.z > 1) {
        el.style.display = 'none';
        return;
      }
      el.style.display = 'flex';
      const sx = (tmp.x * 0.5 + 0.5) * w;
      const sy = (-tmp.y * 0.5 + 0.5) * h;
      el.style.transform = `translate(-50%, -100%) translate(${sx}px, ${sy}px)`;
    });
  }

  // Handle Resize cleanly
  window.addEventListener('resize', () => {
    const w = container.clientWidth;
    const h = Math.max(1, container.clientHeight);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  });

  // 60fps Frame-by-Frame Animation Loop
  const clock = new THREE.Clock();
  function animate() {
    requestAnimationFrame(animate);
    const t = clock.getElapsedTime();

    currentAgentsData.forEach((agent, i) => {
      const obj = agentMeshes.get(agent.id);
      if (!obj) return;

      const phase = i * 1.1;
      const isReq = agent.status === 'requesting';

      // Smooth head breathing / looking
      obj.head.rotation.y = Math.sin(t * 0.8 + phase) * 0.1;
      obj.head.position.y = 0.74 + Math.sin(t * 2.2 + phase) * 0.015;

      // Left arm typing
      obj.leftArm.rotation.x = Math.sin(t * 9 + phase) * 0.08;

      if (isReq) {
        // Smoothly raise right arm high & wave!
        const targetRot = -2.35 + Math.sin(t * 5.5) * 0.18;
        obj.rightArm.rotation.x += (targetRot - obj.rightArm.rotation.x) * 0.15;
        obj.lampGlow.material.color.setHex(0xf59e0b);
      } else {
        const targetRot = Math.cos(t * 9 + phase) * 0.08;
        obj.rightArm.rotation.x += (targetRot - obj.rightArm.rotation.x) * 0.15;
        obj.lampGlow.material.color.setHex(0xfef08a);
      }
    });

    renderer.render(scene, camera);
    updateOverlayPositions();
  }
  animate();
})();
