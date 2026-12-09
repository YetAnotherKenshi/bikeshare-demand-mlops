const byId = (id) => document.getElementById(id);
const form = byId("scenario");
const weatherNames = ["", "Ясно", "Дымка", "Осадки", "Непогода"];
const number = new Intl.NumberFormat("ru-RU");
const dateLabel = (value) => value.split("-").reverse().join(".");
const degrees = (value) =>
  (value > 0 ? "+" : "") + number.format(value) + " °C";
const timeLabel = (hour) => String(hour).padStart(2, "0") + ":00";
const total = (values) => values.reduce((a, b) => a + b, 0);
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let selected = null;
let historyGeneration = 0;
let curveObserver;

function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function paintCurve(canvas, counts, ceiling) {
  const { width, height } = canvas.getBoundingClientRect();
  if (!width || !height) return;
  const density = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * density);
  canvas.height = Math.round(height * density);
  const ctx = canvas.getContext("2d");
  ctx.scale(canvas.width / width, canvas.height / height);

  const slot = width / counts.length;
  const points = counts.map((value, hour) => ({
    x: (hour + 0.5) * slot,
    y: height * (1 - value / ceiling),
  }));
  const line = new Path2D();
  line.moveTo(points[0].x, points[0].y);
  // Monotone cubic interpolation preserves the measured peak and trough of each interval.
  const slopes = points.map((point, index) => {
    if (index === 0) return points[1].y - point.y;
    if (index === points.length - 1) return point.y - points[index - 1].y;
    const before = point.y - points[index - 1].y;
    const after = points[index + 1].y - point.y;
    return before * after > 0 ? (2 * before * after) / (before + after) : 0;
  });
  for (let hour = 1; hour < points.length; hour++) {
    const start = points[hour - 1];
    const end = points[hour];
    line.bezierCurveTo(
      start.x + slot / 3,
      start.y + slopes[hour - 1] / 3,
      end.x - slot / 3,
      end.y - slopes[hour] / 3,
      end.x,
      end.y,
    );
  }
  const area = new Path2D(line);
  area.lineTo(points.at(-1).x, height);
  area.lineTo(points[0].x, height);
  area.closePath();
  const fill = ctx.createLinearGradient(0, 0, 0, height);
  fill.addColorStop(0, "rgba(55, 134, 255, .30)");
  fill.addColorStop(1, "rgba(55, 134, 255, .025)");
  ctx.fillStyle = fill;
  ctx.fill(area);
  ctx.strokeStyle = getComputedStyle(canvas).color;
  ctx.lineWidth = 2.8;
  ctx.lineCap = "round";
  ctx.stroke(line);
}

function drawProfile(counts, peak) {
  const roughStep = Math.max(1, (peak * 1.05) / 4);
  const unit = Math.max(1, 10 ** Math.floor(Math.log10(roughStep)) / 2);
  const step = Math.ceil(roughStep / unit) * unit;
  const ceiling = step * 4;
  const chart = byId("chart");
  const readout = byId("readout");
  const canvas = byId("curve");
  curveObserver?.disconnect();
  curveObserver = new ResizeObserver(() => paintCurve(canvas, counts, ceiling));
  curveObserver.observe(canvas);
  byId("mean-rule").style.bottom =
    (100 * total(counts)) / counts.length / ceiling + "%";
  const bars = counts.map((value, hour) => {
    const bar = element("button", "");
    bar.type = "button";
    bar.setAttribute(
      "aria-label",
      timeLabel(hour) + ", поездок " + number.format(value),
    );
    bar.style.setProperty("--height", (100 * value) / ceiling + "%");
    bar.tabIndex = hour === 0 ? 0 : -1;
    bar.onpointermove = (event) => {
      if (event.pointerType !== "touch" && !bar.classList.contains("is-current"))
        highlight(hour);
    };
    bar.onclick = () => highlight(hour);
    bar.onfocus = () => highlight(hour);
    bar.onblur = (event) => {
      if (!chart.contains(event.relatedTarget)) highlight();
    };
    bar.onkeydown = (event) => {
      const target = {
        ArrowLeft: Math.max(0, hour - 1),
        ArrowRight: Math.min(23, hour + 1),
        Home: 0,
        End: 23,
      }[event.key];
      if (target === undefined) return;
      event.preventDefault();
      bars.forEach((item, index) => {
        item.tabIndex = index === target ? 0 : -1;
      });
      bars[target].focus();
    };
    return bar;
  });

  function highlight(hour = -1) {
    bars.forEach((bar, index) =>
      bar.classList.toggle("is-current", index === hour),
    );
    readout.hidden = hour < 0;
    if (readout.hidden) return;
    readout.textContent = timeLabel(hour) + " · " + number.format(counts[hour]);
    readout.style.setProperty("--height", (100 * counts[hour]) / ceiling + "%");
    readout.style.setProperty(
      "--position",
      (100 * (hour + 0.5)) / counts.length + "%",
    );
  }

  chart.replaceChildren(...bars);
  chart.onpointerleave = () => {
    highlight(bars.indexOf(chart.querySelector(":focus-visible")));
  };
  highlight();
  byId("y-axis").replaceChildren(
    ...[4, 3, 2, 1, 0].map((tick) =>
      element("span", number.format(tick * step)),
    ),
  );
  byId("hours").replaceChildren(
    ...counts.map((value, hour) => {
      const row = element("tr", "");
      if (value === peak) row.className = "is-peak";
      row.append(
        element("td", timeLabel(hour)),
        element("td", number.format(value)),
      );
      return row;
    }),
  );
}

function markSelected() {
  byId("history-list")
    .querySelectorAll(".history-row")
    .forEach((row) =>
      row.setAttribute("aria-pressed", String(row.dataset.id === selected)),
    );
}

function showForecast(forecast) {
  selected = forecast.id;
  const counts = forecast.hourly;
  const sum = total(counts);
  const peak = Math.max(...counts);
  const peakHour = counts.indexOf(peak);
  byId("summary").hidden = false;
  byId("empty").hidden = true;
  byId("output").hidden = false;
  byId("view-switch").hidden = false;
  byId("total").textContent = number.format(sum);
  byId("average").textContent = number.format(Math.round(sum / counts.length));
  byId("peak").textContent = number.format(peak);
  byId("peak-hour").textContent = timeLabel(peakHour);
  byId("peak-hour").hidden = false;
  drawProfile(counts, peak);
  markSelected();
}

function restore(forecast) {
  form.elements.scenario_date.value = forecast.scenario_date;
  form.elements.holiday.checked = forecast.holiday;
  form.elements.weather.value = forecast.weather;
  form.elements.temp_c.value = forecast.temp_c;
  byId("status").textContent = "";
  showForecast(forecast);
}

async function loadHistory() {
  const generation = ++historyGeneration;
  const list = byId("history-list");
  try {
    const filter = byId("filter").value;
    const response = await fetch(
      "/api/forecasts?limit=10" + (filter ? "&weather=" + filter : ""),
    );
    if (!response.ok) throw Error();
    const forecasts = await response.json();
    if (generation !== historyGeneration) return;
    if (!selected && forecasts.length) restore(forecasts[0]);
    const entries = forecasts.map((item) => {
      const row = element("button", "");
      row.type = "button";
      row.className = "history-row history-grid";
      row.dataset.id = item.id;
      row.setAttribute("aria-pressed", String(item.id === selected));
      const date = element("span", dateLabel(item.scenario_date));
      date.className = "history-date";
      const weather = element("span", weatherNames[item.weather]);
      weather.className = "history-weather";
      weather.dataset.weather = item.weather;
      const temperature = element("span", degrees(item.temp_c));
      temperature.className = "history-temp";
      const peak = element(
        "span",
        timeLabel(item.hourly.indexOf(Math.max(...item.hourly))),
      );
      peak.className = "history-peak";
      const trips = element("span", number.format(total(item.hourly)));
      trips.className = "history-count";
      const arrow = element("span", "↗");
      arrow.className = "history-arrow";
      arrow.setAttribute("aria-hidden", "true");
      row.setAttribute(
        "aria-label",
        [
          date.textContent,
          weather.textContent,
          temperature.textContent,
          "пик в " + peak.textContent,
          "поездок " + trips.textContent,
        ].join(", "),
      );
      weather.append(element("small", degrees(item.temp_c)));
      row.append(date, weather, temperature, peak, trips, arrow);
      row.onclick = () => {
        if (form.querySelector("button").disabled) return;
        restore(item);
        byId("profile-title").scrollIntoView({ block: "center" });
      };
      return row;
    });
    if (!entries.length)
      entries.push(
        element(
          "p",
          filter
            ? "Для этой погоды расчётов пока нет."
            : "Сохранённые прогнозы появятся здесь.",
        ),
      );
    list.replaceChildren(...entries);
  } catch {
    if (generation === historyGeneration)
      list.replaceChildren(
        element("p", "Не удалось загрузить историю. Обновите страницу."),
      );
  }
}

form.onsubmit = async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  const status = byId("status");
  button.disabled = true;
  status.textContent = "Рассчитываем 24 часа…";
  const values = form.elements;
  const scenario = {
    scenario_date: values.scenario_date.value,
    holiday: values.holiday.checked,
    temp_c: Number(values.temp_c.value),
    weather: Number(values.weather.value),
  };
  try {
    const post = await fetch("/api/forecasts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(scenario),
    });
    if (!post.ok)
      throw Error("Сервис не принял сценарий. Проверьте поля и повторите.");
    const { id } = await post.json();
    for (let attempt = 0; attempt < 60; attempt++) {
      const response = await fetch("/api/forecasts/" + id);
      if (response.ok) {
        showForecast(await response.json());
        status.textContent = "";
        if (window.matchMedia("(max-width: 760px)").matches)
          byId("summary").scrollIntoView({ block: "start" });
        await loadHistory();
        return;
      }
      if (response.status !== 404)
        throw Error("Не удалось получить прогноз. Проверьте историю позже.");
      await delay(500);
    }
    status.textContent = "Сценарий в очереди. Обновите историю позже.";
  } catch (error) {
    status.textContent =
      error instanceof TypeError
        ? "Сервис недоступен. Повторите попытку."
        : error.message;
  } finally {
    button.disabled = false;
  }
};

function setTableView(showTable) {
  byId("table-view").hidden = !showTable;
  byId("graph-view").hidden = showTable;
  byId("table-button").setAttribute("aria-pressed", String(showTable));
  byId("graph-button").setAttribute("aria-pressed", String(!showTable));
}

byId("table-button").onclick = () => setTableView(true);
byId("graph-button").onclick = () => setTableView(false);
const navigation = document.querySelectorAll(".tabs a");
const historyObserver = new IntersectionObserver(
  ([entry]) => {
    const inHistory = entry.boundingClientRect.top < window.innerHeight * 0.45;
    navigation.forEach((link) => {
      if (link.hash === (inHistory ? "#history" : "#overview"))
        link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
  },
  { rootMargin: "0px 0px -55% 0px" },
);
historyObserver.observe(byId("history"));

byId("filter").onchange = loadHistory;
loadHistory();
