(function () {
  var $ = function (id) { return document.getElementById(id); };
  var year = document.getElementById("year");
  if (year) { year.textContent = String(new Date().getFullYear()); }
  var errorBox = $("error");
  $("run").addEventListener("click", function () {
    errorBox.textContent = "";
    $("result").value = "";
    var body = JSON.stringify({
      operation: $("operation").value,
      algorithm: $("algorithm").value,
      mode: $("mode").value,
      key: $("key").value,
      value: $("value").value,
      randomIv: $("randomIv").checked
    });
    fetch("/api/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: body })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok) { errorBox.textContent = res.j.error || "Unknown error."; return; }
        $("result").value = res.j.result;
      })
      .catch(function () { errorBox.textContent = "The local server is not reachable. Start server.py first."; });
  });
  $("clear").addEventListener("click", function () {
    ["key", "value", "result"].forEach(function (id) { $(id).value = ""; });
    errorBox.textContent = "";
  });
})();
