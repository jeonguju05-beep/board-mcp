// data-copy="요소 id" 버튼: 그 요소의 글자를 클립보드에 복사한다.
document.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-copy]");
  if (!btn) return;
  const src = document.getElementById(btn.dataset.copy);
  const label = (btn.dataset.label ??= btn.textContent);
  let ok = true;
  try {
    await navigator.clipboard.writeText(src.textContent.trim());
  } catch {
    // 클립보드를 못 쓰면 글자를 선택해 두고 직접 복사하게 한다
    ok = false;
    const details = src.closest("details");
    if (details) details.open = true;
    getSelection().selectAllChildren(src);
  }
  btn.textContent = ok ? "복사했습니다" : "Ctrl+C로 복사하세요";
  clearTimeout(btn._t);
  btn._t = setTimeout(() => { btn.textContent = label; }, 2500);
});
