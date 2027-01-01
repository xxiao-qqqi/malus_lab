"""浏览器外观与无障碍偏好桥接，不参与物理计算。"""

BROWSER_SCRIPT = r'''
<script>
(() => {
  const dark = window.matchMedia('(prefers-color-scheme: dark)');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const compact = window.matchMedia('(max-width: 899px)');
  let previous = '';
  let resizeFrame = 0;
  function resizeVisiblePlots() {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => emitEvent('lab_resize', {}));
  }
  // Observe the workspace, not Plotly's generated SVG, to avoid resize loops.
  const resizeObserver = new ResizeObserver(resizeVisiblePlots);
  for (const element of document.querySelectorAll('.lab-workspace, .lab-analysis-panels')) {
    resizeObserver.observe(element);
  }
  function syncPreferences(force = false) {
    const preferences = { dark: dark.matches, reduced_motion: motion.matches, compact: compact.matches };
    const current = JSON.stringify(preferences);
    if (force || current !== previous) {
      previous = current;
      emitEvent('lab_preferences', preferences);
    }
  }
  for (const query of [dark, motion, compact]) {
    query.addEventListener('change', () => syncPreferences());
  }
  window.addEventListener('resize', resizeVisiblePlots);
  window.visualViewport?.addEventListener('resize', resizeVisiblePlots);
  window.addEventListener('pagehide', () => {
    resizeObserver.disconnect();
    cancelAnimationFrame(resizeFrame);
  }, { once: true });
  document.addEventListener('keydown', event => {
    if (!event.target.closest('.lab-curve')) return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      emitEvent('lab_chart_step', { delta: event.key === 'ArrowLeft' ? -1 : 1 });
    }
  });
  window.malusUI = {
    syncPreferences: () => syncPreferences(true),
    resetWorkspaceScroll: () => requestAnimationFrame(() => {
      document.querySelector('.lab-workspace')?.scrollTo({ top: 0, behavior: 'instant' });
    }),
  };
})();
</script>
'''
