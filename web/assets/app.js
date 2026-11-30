/* =====================================================================
   app.js  -  Versión 1.0
   Cuatro detalles: botón «Copiar» en los bloques de código, panel lateral
   desplegable, filtro de prácticas en la portada y posición del panel lateral. Sin librerías.
   ===================================================================== */
(function () {
  // 1) Botón de copiar en cada bloque de código
  document.querySelectorAll(".codehilite").forEach(function (bloque) {
    var boton = document.createElement("button");
    boton.className = "copiar";
    boton.type = "button";
    boton.textContent = "Copiar";
    boton.addEventListener("click", function () {
      var texto = bloque.querySelector("pre").innerText;
      var hecho = function () {
        boton.textContent = "Copiado";
        setTimeout(function () { boton.textContent = "Copiar"; }, 1400);
      };
      if (navigator.clipboard) {
        navigator.clipboard.writeText(texto).then(hecho);
      } else {
        var t = document.createElement("textarea");
        t.value = texto; document.body.appendChild(t); t.select();
        document.execCommand("copy"); document.body.removeChild(t); hecho();
      }
    });
    bloque.appendChild(boton);
  });

  // 2) Panel lateral: cajón que se abre con el botón, se cierra al pulsar fuera,
  //    con Esc o al elegir una práctica
  var menu = document.querySelector(".menu");
  var velo = document.querySelector(".velo");
  var panel = document.querySelector(".lateral");
  // Cajón flotante: en móvil y en la portada. Si no, el panel empuja el contenido
  var flotante = function () {
    return window.matchMedia("(max-width: 860px)").matches || !panel || panel.classList.contains("flotante");
  };
  if (menu) {
    var abrir = function (si) {
      document.body.classList.toggle("menu-abierto", si);
      menu.setAttribute("aria-expanded", si ? "true" : "false");
      menu.querySelector(".icono").innerHTML = si ? "&#10005;" : "&#9776;";
      menu.querySelector(".txt").textContent = si ? "Cerrar" : "Prácticas";
      if (velo) velo.hidden = !(si && flotante());
      if (!flotante()) { try { localStorage.setItem("panel", si ? "1" : "0"); } catch (e) {} }
    };
    // Estado inicial (el script del principio de la página ya aplicó la clase)
    abrir(document.body.classList.contains("menu-abierto") && !flotante());
    if (flotante()) document.body.classList.remove("menu-abierto");
    menu.addEventListener("click", function () {
      abrir(!document.body.classList.contains("menu-abierto"));
    });
    if (velo) velo.addEventListener("click", function () { abrir(false); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && flotante()) abrir(false);
    });
    document.querySelectorAll(".lateral a").forEach(function (a) {
      a.addEventListener("click", function () { if (flotante()) abrir(false); });
    });
  }

  // 4) El panel lateral conserva su posición al cambiar de práctica
  //    (cada práctica es una página nueva, así que se guarda el scroll)
  var lateral = document.querySelector(".lateral");
  if (lateral) {
    var CLAVE = "lateral-scroll";
    var guardar = function () {
      try { sessionStorage.setItem(CLAVE, String(lateral.scrollTop)); } catch (e) {}
    };
    var previo = null;
    try { previo = sessionStorage.getItem(CLAVE); } catch (e) {}
    if (previo !== null) {
      lateral.scrollTop = parseInt(previo, 10) || 0;
    } else {
      var actual = lateral.querySelector("li.actual");
      if (actual) lateral.scrollTop = Math.max(0, actual.offsetTop - 80);
    }
    lateral.addEventListener("scroll", guardar, { passive: true });
    lateral.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", guardar); });
    window.addEventListener("pagehide", guardar);
  }

  // 3) Filtro de la portada
  var filtro = document.getElementById("filtro");
  if (filtro) {
    var tarjetas = document.querySelectorAll(".tarjeta");
    var vacio = document.querySelector(".vacio");
    filtro.addEventListener("input", function () {
      var q = filtro.value.trim().toLowerCase();
      var visibles = 0;
      tarjetas.forEach(function (t) {
        var ok = !q || t.textContent.toLowerCase().indexOf(q) !== -1;
        t.style.display = ok ? "" : "none";
        if (ok) visibles++;
      });
      if (vacio) vacio.style.display = visibles ? "none" : "block";
    });
  }
})();
