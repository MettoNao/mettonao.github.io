/* FFFF press kit: language menu. */
(function () {
  'use strict';

  // ---- 言語メニュー：外側クリック・Esc で閉じる ----------------------------------
  const langMenu = document.querySelector('.kit-lang');
  if (langMenu) {
    document.addEventListener('click', (event) => {
      if (langMenu.open && !langMenu.contains(event.target)) langMenu.open = false;
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && langMenu.open) {
        langMenu.open = false;
        langMenu.querySelector('summary').focus();
      }
    });
  }
})();
