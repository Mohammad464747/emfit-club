(function () {
  document.body.classList.add("is-loading");
  const ready = function () {
    document.body.classList.remove("is-loading");
    document.body.classList.add("page-ready");
  };
  if (document.readyState === "complete") {
    setTimeout(ready, 120);
  } else {
    window.addEventListener("load", function () {
      setTimeout(ready, 120);
    });
  }
  setTimeout(ready, 1600);
})();

(function () {
  const items = document.querySelectorAll(
    ".aleef-hero .col-lg-8, .hero-qr-panel, section > .container, .menu-entry, .product-card, .contact-panel, .map-box"
  );
  if (!items.length) return;
  items.forEach(function (item) {
    item.classList.add("reveal-on-scroll");
  });
  if (!("IntersectionObserver" in window)) {
    items.forEach(function (item) {
      item.classList.add("is-visible");
    });
    return;
  }
  const observer = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    {threshold: 0.12, rootMargin: "0px 0px -40px 0px"}
  );
  items.forEach(function (item) {
    observer.observe(item);
  });
})();

(function () {
  const key = "emfit-theme";
  const root = document.documentElement;
  const apply = (theme) => root.setAttribute("data-bs-theme", theme);
  apply(localStorage.getItem(key) || "light");
  const toggle = document.getElementById("themeToggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      const next = root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
      localStorage.setItem(key, next);
      apply(next);
    });
  }
})();

(function () {
  const service = document.getElementById("id_service");
  const staff = document.getElementById("id_assigned_staff");
  const date = document.getElementById("id_booking_date");
  const time = document.getElementById("id_start_time");
  if (!service || !staff || !time) return;
  const base = window.location.pathname.split("/booking/")[0];
  const staffEndpoint = `${base}/booking/available-staff/`;
  const slotsEndpoint = `${base}/booking/available-slots/`;
  async function loadStaff() {
    if (!service.value) return;
    const response = await fetch(`${staffEndpoint}?service=${service.value}`, {headers: {"X-Requested-With": "XMLHttpRequest"}});
    if (!response.ok) return;
    const data = await response.json();
    staff.innerHTML = "";
    data.staff.forEach(function (item) {
      const option = document.createElement("option");
      option.value = item.id;
      option.textContent = item.name;
      staff.appendChild(option);
    });
    await loadSlots();
  }
  async function loadSlots() {
    if (!service.value || !staff.value || !date.value) return;
    const params = new URLSearchParams({service: service.value, staff: staff.value, date: date.value});
    const response = await fetch(`${slotsEndpoint}?${params}`, {headers: {"X-Requested-With": "XMLHttpRequest"}});
    if (!response.ok) return;
    const data = await response.json();
    time.innerHTML = "";
    data.slots.forEach(function (item) {
      const option = document.createElement("option");
      option.value = item.value;
      option.textContent = item.label;
      time.appendChild(option);
    });
  }
  service.addEventListener("change", loadStaff);
  staff.addEventListener("change", loadSlots);
  if (date) date.addEventListener("change", loadSlots);
})();
