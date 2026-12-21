/* HTML5 Drag-and-Drop Reorder Helper with optimistic UI + rollback */
const DragSort = (function () {
  function attach(container, itemSelector, onOrderChanged) {
    if (!container) return;
    let dragged = null;

    container.querySelectorAll(itemSelector).forEach(function (item) {
      item.setAttribute("draggable", "true");

      item.addEventListener("dragstart", function () {
        dragged = item;
        item.classList.add("is-dragging");
      });

      item.addEventListener("dragend", function () {
        item.classList.remove("is-dragging");
        dragged = null;
      });

      item.addEventListener("dragover", function (e) {
        e.preventDefault();
        if (!dragged || dragged === item) return;
        const rect = item.getBoundingClientRect();
        const after = e.clientY > rect.top + rect.height / 2;
        if (after) item.parentNode.insertBefore(dragged, item.nextSibling);
        else item.parentNode.insertBefore(dragged, item);
      });

      item.addEventListener("drop", function (e) {
        e.preventDefault();
        const orderedIds = Array.from(container.querySelectorAll(itemSelector))
          .map(function (el) { return Number(el.getAttribute("data-id")); })
          .filter(Boolean);
        if (onOrderChanged) onOrderChanged(orderedIds);
      });
    });
  }

  return { attach };
})();
