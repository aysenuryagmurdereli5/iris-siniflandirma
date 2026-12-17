// Küçük arayüz yardımcıları (sayfa içine yazılan inline JavaScript yerine harici dosya).

// 1) data-select-all=".sel": tıklanınca o seçiciyle eşleşen tüm checkbox'ları işaretler / kaldırır
document.querySelectorAll("[data-select-all]").forEach(function (master) {
  master.addEventListener("click", function () {
    document.querySelectorAll(master.dataset.selectAll).forEach(function (box) {
      box.checked = master.checked;
    });
  });
});

// 2) data-confirm="Mesaj": form gönderilmeden önce onay kutusu gösterir
document.querySelectorAll("form[data-confirm]").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });
});
