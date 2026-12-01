// Cambia el aspecto de la captura y de la página. Sin cookies ni peticiones a otros sitios.
(function () {
    var img = document.getElementById("shot"), root = document.documentElement
    var base = img.getAttribute("src").replace("fabrica.webp", "")
    var buttons = [].slice.call(document.querySelectorAll(".sw"))
    buttons.forEach(function (b) {
        b.addEventListener("click", function () {
            var look = b.dataset.look
            root.dataset.look = look
            img.src = base + look + ".webp"
            img.alt = img.dataset.alt + ": " + b.textContent
            document.querySelector("meta[name=theme-color]").content = getComputedStyle(root).getPropertyValue("--bg").trim()
            buttons.forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)) })
        })
    })
})()
