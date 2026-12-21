/* Reusable skeleton loaders and error-with-retry state */
const SkeletonUI = (function () {
  function tableRows(cols, rows) {
    const r = rows || 8;
    const c = cols || 5;
    let html = "";
    for (let i = 0; i < r; i += 1) {
      let tds = "";
      for (let j = 0; j < c; j += 1) {
        const w = j === 0 ? "70%" : j === c - 1 ? "45%" : "60%";
        tds += `<td><div class="skeleton" style="width:${w};"></div></td>`;
      }
      html += `<tr>${tds}</tr>`;
    }
    return html;
  }

  function listItems(count) {
    const n = count || 5;
    let html = "";
    for (let i = 0; i < n; i += 1) {
      html += `<div class="card" style="padding:1rem;margin-bottom:0.65rem;">
        <div class="skeleton" style="width:65%;margin-bottom:0.45rem;"></div>
        <div class="skeleton" style="width:40%;height:0.75rem;"></div>
      </div>`;
    }
    return html;
  }

  function formFields(count) {
    const n = count || 4;
    let html = "";
    for (let i = 0; i < n; i += 1) {
      html += `<div class="form-field">
        <div class="skeleton" style="width:28%;height:0.75rem;margin-bottom:0.4rem;"></div>
        <div class="skeleton" style="width:100%;height:2.4rem;"></div>
      </div>`;
    }
    return html;
  }

  function errorRow(colSpan, msg, retryGlobalCall) {
    return `<tr><td colspan="${colSpan}" style="text-align:center;padding:2rem;">
      <p class="form-error" style="margin-bottom:0.75rem;">${UIHelper.escapeHtml(msg)}</p>
      <button type="button" class="btn btn-secondary btn--sm" onclick="${retryGlobalCall}">Retry</button>
    </td></tr>`;
  }

  return { tableRows, listItems, formFields, errorRow };
})();
