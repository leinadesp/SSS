/* =====================================================================
   app.js  -  Versión 1.0
   Cuatro detalles: botón «Copiar» en los bloques de código, menú lateral
   en móvil, filtro de prácticas en la portada y posición del panel lateral. Sin librerías.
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

  // 2) Panel lateral: en escritorio se muestra u oculta a voluntad (y se recuerda);
  //    en pantallas pequeñas es un menú que se despliega
  var menu = document.querySelector(".menu");
  var enMovil = function () { return window.matchMedia("(max-width: 860px)").matches; };
  if (document.querySelector(".lateral.solo-movil")) document.body.classList.add("portada");
  if (menu) {
    menu.addEventListener("click", function () {
      if (enMovil()) {
        document.body.classList.toggle("menu-abierto");
      } else {
        var oculto = document.body.classList.toggle("lateral-oculto");
        try { localStorage.setItem("panel", oculto ? "0" : "1"); } catch (e) {}
      }
    });
    document.querySelectorAll(".lateral a").forEach(function (a) {
      a.addEventListener("click", function () {
        document.body.classList.remove("menu-abierto");
      });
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
