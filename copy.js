// The examples are complete HTML. Only add controls where copying is available.
for (const block of document.querySelectorAll('pre[data-copy]')) {
  const code = block.querySelector('code');
  if (!code || !navigator.clipboard?.writeText) continue;

  const panel = document.createElement('div');
  panel.className = 'snippet';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy';
  button.textContent = 'Copy';
  button.setAttribute('aria-label', 'Copy ' + block.dataset.copy);
  button.title = button.getAttribute('aria-label');
  const status = document.createElement('span');
  status.className = 'copy-status';
  status.setAttribute('role', 'status');
  let reset;

  button.addEventListener('click', async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(code.textContent);
      status.textContent = 'Copied';
    } catch {
      // A browser may expose the API but deny permission.
      const selection = window.getSelection();
      selection.selectAllChildren(code);
      status.textContent = 'Text selected. Copy manually.';
    }
    reset = setTimeout(() => { status.textContent = ''; }, 2500);
  });

  block.before(panel);
  panel.append(block, button, status);
}
