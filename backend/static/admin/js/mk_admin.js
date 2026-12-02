document.addEventListener('DOMContentLoaded', function () {
  var footer = document.querySelector('.app-footer');
  if (footer) {
    var year = new Date().getFullYear();
    footer.innerHTML =
      '<div class="d-flex flex-column flex-sm-row justify-content-between align-items-center w-100 px-2">' +
      '<span>&copy; ' + year + ' MediKonnect Kenya &middot; PPB Cap 244 &amp; ODPC DPA 2019 Compliant</span>' +
      '<span class="fw-semibold">Designed by Asman Musa</span>' +
      '</div>';
  }
});
