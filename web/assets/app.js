/* =====================================================================
   app.js  -  Versión 1.0
   Tres detalles: botón «Copiar» en los bloques de código, menú lateral
   en móvil y filtro de prácticas en la portada. Sin librerías.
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

  // 2) Menú lateral en pantallas pequeñas
  var menu = document.querySelector(".menu");
  if (menu) {
    menu.addEventListener("click", function () {
      document.body.classList.toggle("menu-abierto");
    });
    document.querySelectorAll(".lateral a").forEach(function (a) {
      a.addEventListener("click", function () {
        document.body.classList.remove("menu-abierto");
      });
    });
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
