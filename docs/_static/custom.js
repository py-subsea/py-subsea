document.addEventListener("click", (event) => {
  if (!(event.target instanceof Element)) {
    return;
  }

  const link = event.target.closest(
    "#pst-secondary-sidebar-modal #pst-page-toc-nav a[href]",
  );
  if (link) {
    const dialog = link.closest("dialog");
    if (dialog instanceof HTMLDialogElement && dialog.open) {
      dialog.close();
    }
  }
});
