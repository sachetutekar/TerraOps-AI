// Original layered field illustration. Seeded grain keeps every redraw stable.
function landscape() {
  const c = document.getElementById("hills"),
    g = c.getContext("2d");
  c.width = 3200;
  c.height = 650;
  g.scale(2, 2);
  let seed = 270;
  function rnd() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  function path(fill, d) {
    g.fillStyle = fill;
    g.fill(new Path2D(d));
  }
  function line(col, d, w = 1) {
    g.strokeStyle = col;
    g.lineWidth = w;
    g.stroke(new Path2D(d));
  }
  function oval(x, y, w, h, col) {
    g.fillStyle = col;
    g.beginPath();
    g.ellipse(x, y, w, h, 0, 0, 7);
    g.fill();
  }
  function grad(x, y, b, z, list) {
    let p = g.createLinearGradient(x, y, b, z);
    list.forEach(([n, a]) => p.addColorStop(n, a));
    return p;
  }
  g.fillStyle = grad(0, 0, 0, 270, [
    [0, "#f5f1da"],
    [0.65, "#fff1ce"],
    [1, "#ecd49c"],
  ]);
  g.fillRect(0, 0, 1600, 325);
  oval(1138, 101, 73, 73, "#f0bb58");
  for (let i = 0; i < 28; i++) {
    let x = 500 + 1100 * rnd(),
      y = 16 + 114 * rnd();
    oval(x, y, 80 * rnd() + 20, 1 + rnd() * 3, "#fffbea65");
  }
  for (let i = 0; i < 5; i++) {
    let x = 670 + i * 49,
      y = 54 + Math.sin(i * 1.4) * 9;
    let w = 5 + 5 * rnd();
    line(
      "#606d55",
      "M" +
        x +
        " " +
        y +
        " q" +
        w +
        " -2 " +
        w * 1.4 +
        " 4 q1 -6 " +
        w * 1.35 +
        " -8",
      1.4,
    );
  }
  function hill(col, d) {
    path(col, d + " L1610 340 L0 340Z");
  }
  hill(
    "#d1d4b0",
    "M0 200 Q490 183 688 129 T930 122 Q1040 155 1190 113 T1420 77 Q1520 117 1610 78",
  );
  hill(
    "#b4c39f",
    "M0 226 Q520 175 860 122 Q930 102 1020 146 Q1130 183 1280 123 T1610 65",
  );
  hill(
    "#93a887",
    "M0 220 Q480 217 700 158 Q790 117 934 156 T1160 154 Q1240 123 1320 143 T1610 103",
  );
  hill(
    "#638473",
    "M0 237 Q490 230 730 159 Q815 131 980 186 Q1090 224 1290 148 T1610 113",
  );
  function bush(x, y, a, h, col) {
    oval(x, y, a, h, col);
    for (let i = 0; i < 14; i++) {
      let t = rnd() * 6.28;
      oval(
        x + Math.cos(t) * a * 0.8,
        y + Math.sin(t) * h * 0.75,
        a * (0.15 + rnd() * 0.25),
        h * (0.18 + rnd() * 0.24),
        col,
      );
    }
  }
  for (let i = 0; i < 95; i++) {
    let x = 1170 + rnd() * 440;
    bush(x, 155 - (x - 1170) * 0.084, 4 + rnd() * 12, 4 + 9 * rnd(), "#507464");
  }
  hill(
    "#dfb554",
    "M0 265 Q485 204 805 165 Q900 146 1060 188 Q1350 265 1610 126",
  );
  for (let i = 0; i < 14; i++) {
    line(
      "#c2933d",
      "M610 " +
        (198 + 5 * i) +
        " Q824 " +
        (129 + i * 2) +
        " 1060 " +
        (188 + i * 2),
      1.25,
    );
  }
  hill(
    "#adc071",
    "M0 267 Q570 233 785 207 Q990 185 1185 160 Q1400 111 1610 165",
  );
  function tree(x, y, h) {
    g.fillStyle = "#4d4c2a";
    g.fillRect(x - 1.3, y - h / 2, 2.6, h / 2);
    bush(x, y - h * 0.54, h * 0.102, h * 0.43, "#1e4a38");
    oval(x - 1.9, y - h * 0.6, h * 0.055, h * 0.32, "#36604a");
  }
  for (let [x, y, h] of [
    [1220, 158, 49],
    [1236, 156, 71],
    [1252, 154, 42],
    [1405, 151, 69],
    [1424, 151, 48],
    [1480, 163, 75],
    [1498, 165, 62],
    [1510, 166, 45],
    [864, 176, 38],
    [877, 175, 29],
  ])
    tree(x, y, h);
  function house(x, y, s) {
    g.save();
    g.translate(x, y);
    g.scale(s, s);
    path("#fff3cf", "M0 0V-27L21 -48L43 -27V0Z");
    path("#d6c891", "M43 0V-27H108V0Z");
    path("#ac532e", "M-5 -25L20 -51H88L114 -25H43L21 -44L2 -25Z");
    path("#723e2c", "M21 -51L45 -26H114V-23H42Z");
    g.fillStyle = "#344737";
    g.fillRect(13, -21, 15, 21);
    g.fillRect(17, -34, 7, 7);
    for (let k = 0; k < 3; k++) g.fillRect(52 + k * 18, -19, 8, 10);
    g.restore();
  }
  house(1349, 151, 0.55);
  house(1266, 154, 0.83);
  for (let i = 0; i < 27; i++)
    bush(
      1190 + 260 * rnd(),
      155 + 6 * rnd(),
      13 * rnd(),
      3 + 6 * rnd(),
      "#477049",
    );
  hill("#7e9a4e", "M0 290 Q790 278 1100 183 Q1280 131 1610 174");
  for (let i = 0; i < 31; i++)
    line(
      "#aec265",
      "M" +
        (1180 + 11 * i) +
        " 168 Q" +
        (1010 + i * 18) +
        " 190 " +
        (810 + i * 28) +
        " 267",
      3,
    );
  hill("#ebc060", "M0 329 Q760 299 1130 228 Q1340 184 1610 151");
  for (let i = 0; i < 12; i++)
    line(
      "#cb8d35",
      "M1610 " +
        (155 + i * 3) +
        " Q1370 " +
        (175 + i * 3.8) +
        " 970 " +
        (270 + 4 * i),
      1.8,
    );
  hill("#446b3e", "M0 305 Q495 270 780 191 Q926 150 1130 213 T1610 275");
  for (let i = 0; i < 26; i++) {
    let x = 833 + i * 11;
    line(
      "#89a252",
      "M" +
        x +
        " " +
        (184 + 0.00096 * (x - 887) ** 2) +
        " Q" +
        (1030 + i * 12) +
        " " +
        (220 + i * 0.4) +
        " " +
        (1060 + i * 26) +
        " 321",
      3.9,
    );
  }
  hill("#204f3c", "M0 252 Q510 140 809 223 T1210 247 Q1480 161 1610 201");
  for (let i = 0; i < 28; i++) {
    let x = 1550 - i * 13;
    line(
      i % 3 == 0 ? "#80a053" : "#567d43",
      "M" +
        x +
        " " +
        (194 + 0.00048 * (x - 1525) ** 2) +
        " Q" +
        (1380 - i * 21) +
        " " +
        (235 + 2 * i) +
        " " +
        (1360 - i * 32) +
        " 326",
      4.8,
    );
  }
  hill("#123f32", "M0 312 Q375 228 813 254 T1270 306 Q1450 255 1610 211");
  for (let i = 0; i < 30; i++) {
    let x = 505 + rnd() * 205;
    bush(x, 234 - 28 * Math.cos(x / 102), 18, 15, "#254d32");
  }
  for (let i = 0; i < 5; i++)
    tree(650 + i * 21, 241 - rnd() * 18, 41 + 55 * rnd());
  g.fillStyle = grad(0, 0, 1000, 0, [
    [0, "#f6f4e8"],
    [0.39, "#f6f4e8"],
    [0.52, "#f6f4e8e8"],
    [0.68, "#f6f4e862"],
    [0.93, "#f6f4e800"],
  ]);
  g.fillRect(0, 0, 1600, 325);
  let p = g.getImageData(0, 0, c.width, c.height);
  for (let i = 0; i < p.data.length; i += 4) {
    let grain = (rnd() - 0.5) * 18;
    for (let j = i; j < i + 3; j++) p.data[j] += grain;
  }
  g.putImageData(p, 0, 0);
}
