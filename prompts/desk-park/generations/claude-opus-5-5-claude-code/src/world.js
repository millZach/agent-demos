// The desk, the light and the room reflected in everything.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

export async function buildWorld(renderer, scene, tex) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  let envIntensity = 1.0;
  if (tex.envFile) {
    const hdr = await new HDRLoader().loadAsync(tex.envFile);
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = pmrem.fromEquirectangular(hdr).texture;
    scene.background = hdr;
    scene.backgroundBlurriness = 0.12;
    envIntensity = tex.envIntensity ?? 1.0;
  } else {
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.03).texture;
    scene.background = new THREE.Color(0x3b3632);
    envIntensity = 0.55;
  }
  scene.environmentIntensity = envIntensity;
  scene.backgroundIntensity = tex.backgroundIntensity ?? envIntensity;

  // the window: one warm key light with a soft shadow that follows the board
  const sunDir = new THREE.Vector3(...(tex.sunDir ?? [-0.55, 0.72, -0.42])).normalize();
  const key = new THREE.DirectionalLight(tex.sunColor ?? 0xfff1dd, tex.sunIntensity ?? 3.2);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera;
  sc.left = -0.3; sc.right = 0.3; sc.top = 0.3; sc.bottom = -0.3; sc.near = 0.05; sc.far = 1.6;
  key.shadow.bias = -0.00012;
  key.shadow.normalBias = 0.00035;
  key.shadow.radius = 3.5;
  scene.add(key, key.target);

  // desk top
  const deskMat = new THREE.MeshStandardMaterial({
    color: tex.desk?.map ? 0xffffff : 0x8a623f,
    map: tex.desk?.map ?? null,
    normalMap: tex.desk?.normalMap ?? null,
    roughnessMap: tex.desk?.roughnessMap ?? null,
    roughness: tex.desk?.roughnessMap ? 1.0 : 0.42,
  });
  const desk = new THREE.Mesh(new THREE.PlaneGeometry(...(tex.desk?.size ?? [2.4, 1.4])), deskMat);
  desk.rotation.x = -Math.PI / 2;
  desk.receiveShadow = true;
  scene.add(desk);

  // props made in Blender, if they have been built
  let props = null;
  if (tex.propsFile) {
    const gltf = await new GLTFLoader().loadAsync(tex.propsFile);
    props = gltf.scene;
    props.traverse((o) => {
      if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; }
    });
    scene.add(props);
  }

  return {
    key, desk, props, sunDir,
    update(board) {
      const p = board.root.position;
      key.target.position.set(p.x, 0, p.z);
      key.position.copy(key.target.position).addScaledVector(sunDir, 0.8);
      key.target.updateMatrixWorld();
    },
  };
}
