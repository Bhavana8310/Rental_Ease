let vacantUnitsCache = [];
let tenantsCache = [];

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function showToast(message, type = "success") {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.className = `toast ${type}`;
  setTimeout(() => {
    toast.classList.add("hidden");
  }, 4500);
}

function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });
}

async function loadOverview() {
  const s = await api("/api/overview");
  document.getElementById("kpi-total-properties").textContent = s.total_properties;
  document.getElementById("kpi-occupied-units").textContent = `${s.occupied_units} / ${s.total_units}`;
  document.getElementById("kpi-vacant-units").textContent = s.vacant_units;
  document.getElementById("kpi-overdue-count").textContent = s.overdue_count;
  document.getElementById("kpi-total-collected").textContent = `₹${Number(s.total_collected).toLocaleString("en-IN", { minimumFractionDigits: 2 })}`;
}

async function loadProperties() {
  const props = await api("/api/properties");
  const grid = document.getElementById("property-grid");
  grid.innerHTML = props
    .map(
      (p) => `
      <div class="property-card">
        <h3>${p.name}</h3>
        <div>City: <strong>${p.city}</strong> &bull; Owner: ${p.owner_name}</div>
        <div style="margin-top:6px;">
          Units: <strong>${p.total_units}</strong>
          (<span style="color:#166534;">${p.vacant_units || 0} Vacant</span>,
           <span style="color:#854d0e;">${p.occupied_units || 0} Occupied</span>)
        </div>
      </div>`
    )
    .join("");

  const propSelect = document.getElementById("unit-property");
  propSelect.innerHTML = props
    .map((p) => `<option value="${p.property_id}">${p.name} (${p.city})</option>`)
    .join("");
}

async function loadMoveInDropdowns() {
  const vacantUnits = await api("/api/units?vacant=true");
  vacantUnitsCache = vacantUnits;
  const select = document.getElementById("tenant-unit");
  if (vacantUnits.length === 0) {
    select.innerHTML = `<option value="">No vacant units available</option>`;
  } else {
    select.innerHTML = vacantUnits
      .map(
        (u) =>
          `<option value="${u.unit_id}">Unit #${u.unit_id} — ${u.property_name} (${u.city}, ${u.unit_type})</option>`
      )
      .join("");
  }
  updateRentPreview();
}

function updateRentPreview() {
  const unitId = Number(document.getElementById("tenant-unit").value);
  const unit = vacantUnitsCache.find((u) => u.unit_id === unitId);
  const preview = document.getElementById("rent-preview");
  if (!unit) {
    preview.innerHTML = `Monthly Rent: <strong>N/A</strong>`;
    return;
  }
  preview.innerHTML = `Monthly Rent (${unit.unit_type} at ${unit.property_name}): <strong>₹${Number(unit.monthly_rent).toFixed(2)}</strong>`;
}

async function loadTenants() {
  const tenants = await api("/api/tenants");
  tenantsCache = tenants;
  const tbody = document.querySelector("#tenants-table tbody");
  tbody.innerHTML = tenants
    .map(
      (t) => `
      <tr>
        <td>#${t.tenant_id}</td>
        <td><strong>${t.name}</strong></td>
        <td>${t.phone}</td>
        <td>${t.property_name} <small>(Unit #${t.unit_id} &bull; ${t.unit_type})</small></td>
        <td>${t.move_in_date}</td>
        <td><strong>₹${Number(t.monthly_rent).toFixed(2)}</strong></td>
        <td>₹${Number(t.total_paid).toFixed(2)}</td>
        <td>
          <span class="badge ${t.pending_months > 0 ? "badge-late" : "badge-paid"}">
            ${t.pending_months > 0 ? `${t.pending_months} Due` : "Clear"}
          </span>
        </td>
        <td>
          <button class="btn btn-danger btn-sm" onclick="vacateTenant(${t.tenant_id})">Vacate</button>
        </td>
      </tr>`
    )
    .join("");

  const payTenantSelect = document.getElementById("pay-tenant");
  payTenantSelect.innerHTML = tenants
    .map((t) => `<option value="${t.tenant_id}">${t.name} — ${t.property_name} (Unit #${t.unit_id})</option>`)
    .join("");
  syncPaymentAmount();
}

function syncPaymentAmount() {
  const tid = Number(document.getElementById("pay-tenant").value);
  const tenant = tenantsCache.find((t) => t.tenant_id === tid);
  if (tenant) {
    document.getElementById("pay-amount").value = tenant.monthly_rent;
  }
}

window.vacateTenant = async function (tenantId) {
  try {
    const res = await api(`/api/tenants/${tenantId}/vacate`, { method: "POST" });
    showToast(res.message, "success");
    await refreshAll();
  } catch (err) {
    showToast(err.message, "error");
  }
};

async function loadUnits() {
  const city = document.getElementById("filter-city").value;
  const unitType = document.getElementById("filter-type").value;
  const vacant = document.getElementById("filter-vacant").checked;
  const params = new URLSearchParams();
  if (city) params.set("city", city);
  if (unitType) params.set("unit_type", unitType);
  if (vacant) params.set("vacant", "true");

  const units = await api(`/api/units?${params.toString()}`);
  const tbody = document.querySelector("#units-table tbody");
  tbody.innerHTML = units
    .map(
      (u) => `
      <tr>
        <td>#${u.unit_id}</td>
        <td><strong>${u.property_name}</strong> (${u.city})</td>
        <td>${u.unit_type}</td>
        <td><strong>₹${Number(u.monthly_rent).toFixed(2)}</strong></td>
        <td>
          <span class="badge ${u.status === "Vacant" ? "badge-vacant" : "badge-occupied"}">
            ${u.status}
          </span>
        </td>
        <td>${u.tenant_name || "—"}</td>
      </tr>`
    )
    .join("");
}

async function loadPayments() {
  const payments = await api("/api/payments");
  const tbody = document.querySelector("#payments-table tbody");
  tbody.innerHTML = payments
    .map((p) => {
      const badgeClass = `badge-${p.status.toLowerCase()}`;
      const actions =
        p.status !== "Paid"
          ? `<button class="btn btn-success btn-sm" onclick="updatePaymentStatus(${p.payment_id}, 'Paid')">Mark Paid</button>
             ${p.status === "Pending" ? `<button class="btn btn-danger btn-sm" onclick="updatePaymentStatus(${p.payment_id}, 'Late')">Mark Late</button>` : ""}`
          : "—";
      return `
        <tr>
          <td>#${p.payment_id}</td>
          <td><strong>${p.tenant_name}</strong></td>
          <td>${p.property_name} <small>(#${p.unit_id} ${p.unit_type})</small></td>
          <td>${p.pay_month}</td>
          <td><strong>₹${Number(p.amount).toFixed(2)}</strong></td>
          <td><span class="badge ${badgeClass}">${p.status}</span></td>
          <td>${actions}</td>
        </tr>`;
    })
    .join("");
}

window.updatePaymentStatus = async function (paymentId, status) {
  try {
    const res = await api(`/api/payments/${paymentId}/status`, {
      method: "POST",
      body: JSON.stringify({ status }),
    });
    showToast(res.message, "success");
    await refreshAll();
  } catch (err) {
    showToast(err.message, "error");
  }
};

function renderResultTable(container, columns, rows) {
  if (!columns || columns.length === 0) {
    container.innerHTML = "<p class='card-desc'>No columns returned.</p>";
    return;
  }
  if (rows.length === 0) {
    container.innerHTML = "<p class='card-desc'>Query executed successfully (0 rows returned).</p>";
    return;
  }
  const thead = `<thead><tr>${columns.map((c) => `<th>${c}</th>`).join("")}</tr></thead>`;
  const tbody = `<tbody>${rows
    .map((row) => `<tr>${columns.map((c) => `<td>${row[c] ?? ""}</td>`).join("")}</tr>`)
    .join("")}</tbody>`;
  container.innerHTML = `<table>${thead}${tbody}</table>`;
}

async function setupSqlLab() {
  const queries = await api("/api/queries");
  const btnWrap = document.getElementById("query-buttons");
  btnWrap.innerHTML = Object.entries(queries)
    .map(([id, q]) => `<button class="query-btn" data-qid="${id}">${q.title}</button>`)
    .join("");

  btnWrap.querySelectorAll(".query-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      btnWrap.querySelectorAll(".query-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const data = await api(`/api/queries/${btn.dataset.qid}`);
      document.getElementById("query-title").textContent = data.title;
      document.getElementById("query-desc").textContent = data.description;
      document.getElementById("query-sql").textContent = data.sql;
      renderResultTable(document.getElementById("query-result-wrap"), data.columns, data.rows);
      if (btn.dataset.qid === "q9") {
        await refreshAll();
      }
    });
  });

  const firstBtn = btnWrap.querySelector(".query-btn");
  if (firstBtn) firstBtn.click();
}

async function refreshAll() {
  await Promise.all([
    loadOverview(),
    loadProperties(),
    loadMoveInDropdowns(),
    loadTenants(),
    loadUnits(),
    loadPayments(),
  ]);
}

document.addEventListener("DOMContentLoaded", async () => {
  setupTabs();
  await refreshAll();
  await setupSqlLab();

  document.getElementById("tenant-unit").addEventListener("change", updateRentPreview);
  document.getElementById("pay-tenant").addEventListener("change", syncPaymentAmount);
  document.getElementById("refresh-tenants-btn").addEventListener("click", loadTenants);
  document.getElementById("filter-city").addEventListener("change", loadUnits);
  document.getElementById("filter-type").addEventListener("change", loadUnits);
  document.getElementById("filter-vacant").addEventListener("change", loadUnits);

  document.getElementById("movein-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/move-in", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("tenant-name").value,
          phone: document.getElementById("tenant-phone").value,
          unit_id: document.getElementById("tenant-unit").value,
          move_in_date: document.getElementById("tenant-movein").value,
          pay_month: document.getElementById("tenant-month").value,
          payment_status: document.getElementById("tenant-pay-status").value,
        }),
      });
      showToast(res.message, "success");
      document.getElementById("tenant-name").value = "";
      document.getElementById("tenant-phone").value = "";
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("add-property-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/properties", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("prop-name").value,
          city: document.getElementById("prop-city").value,
          owner_name: document.getElementById("prop-owner").value,
        }),
      });
      showToast(res.message, "success");
      e.target.reset();
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("add-unit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/units", {
        method: "POST",
        body: JSON.stringify({
          property_id: document.getElementById("unit-property").value,
          unit_type: document.getElementById("unit-type").value,
          monthly_rent: document.getElementById("unit-rent").value,
        }),
      });
      showToast(res.message, "success");
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("add-payment-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/payments", {
        method: "POST",
        body: JSON.stringify({
          tenant_id: document.getElementById("pay-tenant").value,
          pay_month: document.getElementById("pay-month").value,
          amount: document.getElementById("pay-amount").value,
          status: document.getElementById("pay-status").value,
        }),
      });
      showToast(res.message, "success");
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("run-custom-sql-btn").addEventListener("click", async () => {
    const out = document.getElementById("custom-sql-result");
    try {
      const data = await api("/api/sql", {
        method: "POST",
        body: JSON.stringify({ sql: document.getElementById("custom-sql").value }),
      });
      renderResultTable(out, data.columns, data.rows);
    } catch (err) {
      out.innerHTML = `<div class="toast error">${err.message}</div>`;
    }
  });
});
