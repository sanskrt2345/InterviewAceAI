import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

// A simple 3D interviewer that reads the question aloud. The mouth moves while it speaks (not true lip-sync).
export default function Avatar({ text }) {
  const box = useRef(null);
  const talking = useRef(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let renderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true }); }
    catch { return setFailed(true); }
    renderer.setSize(180, 180);
    box.current.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 20);
    camera.position.z = 5;
    const light = new THREE.DirectionalLight(0xffffff, 2);
    light.position.set(2, 3, 4);
    scene.add(light, new THREE.AmbientLight(0xffffff, 1));
    const head = new THREE.Group();
    scene.add(head);
    const part = (geometry, color, x, y, z) => {
      const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color }));
      mesh.position.set(x, y, z);
      head.add(mesh);
      return mesh;
    };
    part(new THREE.SphereGeometry(1, 48, 48), 0x8fa6e8, 0, 0, 0);
    const eyes = [-0.33, 0.33].map((x) => part(new THREE.SphereGeometry(0.12, 24, 24), 0x17233c, x, 0.22, 0.93));
    const mouth = part(new THREE.SphereGeometry(0.22, 24, 24), 0x17233c, 0, -0.38, 0.9);
    part(new THREE.TorusGeometry(1.04, 0.07, 12, 60, Math.PI), 0xf2b01e, 0, 0, 0);

    renderer.setAnimationLoop((ms) => {
      const t = ms / 1000;
      head.rotation.y = Math.sin(t * 0.6) * 0.12;
      mouth.scale.set(1, talking.current ? 0.25 + Math.abs(Math.sin(t * 11)) * 0.6 : 0.18, 0.4);
      eyes.forEach((eye) => (eye.scale.y = t % 4 < 0.12 ? 0.1 : 1));
      renderer.render(scene, camera);
    });
    return () => {
      renderer.setAnimationLoop(null);
      scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  const speak = () => {
    if (!window.speechSynthesis) return;
    speechSynthesis.cancel();
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = "en-IN";
    speech.onstart = () => (talking.current = true);
    speech.onend = speech.onerror = () => (talking.current = false);
    speechSynthesis.speak(speech);
  };
  useEffect(() => {
    speak();
    return () => { talking.current = false; window.speechSynthesis?.cancel(); };
  }, [text]);

  return (
    <div className="avatar">
      <div ref={box}>{failed && <small>3D is not supported in this browser.</small>}</div>
      <button className="link" onClick={speak}>Hear question</button>
    </div>
  );
}
