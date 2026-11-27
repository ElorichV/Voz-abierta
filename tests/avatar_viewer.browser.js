import { createAvatarViewer } from '../avatar/web/js/viewer.js';

function check(condition, message) {
  if (!condition) throw new Error(message);
}

export async function testAvatarViewerLifecycle() {
  const container = document.createElement('div');
  container.style.cssText = 'width:320px;height:320px';
  document.body.appendChild(container);
  let viewer;
  try {
    viewer = await createAvatarViewer(container, {
      base: new URL('../avatar/web/', import.meta.url).pathname,
    });
    check(viewer.renderer.getContext().getContextAttributes().preserveDrawingBuffer === false,
      'El visor conserva innecesariamente el buffer de dibujo');
    check(typeof viewer.dispose === 'function', 'El visor no permite liberar sus recursos');
    let geometryDisposals = 0;
    let materialDisposals = 0;
    viewer.scene.traverse((object) => {
      object.geometry?.addEventListener('dispose', () => { geometryDisposals += 1; });
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      materials.filter(Boolean).forEach((material) => {
        material.addEventListener('dispose', () => { materialDisposals += 1; });
      });
    });
    let environmentDisposed = false;
    viewer.scene.environment.addEventListener('dispose', () => { environmentDisposed = true; });
    const sequence = [{ tipo: 'sena', glosa: 'PRUEBA', keyframes: [
      { t: 0, R: { shape: 'plana', loc: 'deletreo', palma: 'frente', dedos: 'arriba' } },
      { t: 0.2, R: { shape: 'plana', loc: 'deletreo', palma: 'frente', dedos: 'arriba' } },
    ] }];
    viewer.playSequence(sequence);
    check(viewer.playing && viewer.timeline.duration > 0, 'La secuencia no se inicia');
    const label = viewer.seek(null, 0.1);
    check(typeof label === 'string', 'No se puede muestrear la secuencia');
    check(viewer.replay() && viewer.playing, 'No se puede repetir la secuencia');
    viewer.dispose();
    const frames = viewer.renderer.info.render.frame;
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    check(viewer.renderer.info.render.frame === frames, 'El visor sigue renderizando tras dispose');
    check(!viewer.playing && container.children.length === 0, 'El visor sigue activo tras dispose');
    check(geometryDisposals > 0 && materialDisposals > 0 && environmentDisposed,
      'No se liberaron los recursos de geometria, materiales y entorno');
    const disposalCount = geometryDisposals + materialDisposals;
    viewer.dispose();
    check(geometryDisposals + materialDisposals === disposalCount, 'dispose no es idempotente');
    check(viewer.playSequence(sequence) === null && !viewer.replay(), 'El visor liberado se reactiva');
    check(viewer.seek(null, 0) === null, 'El visor liberado permite renderizar');
    return { passed: true, geometryDisposals, materialDisposals, environmentDisposed };
  } finally {
    viewer?.dispose?.();
    container.remove();
  }
}
