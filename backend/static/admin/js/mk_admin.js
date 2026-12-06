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

  var userIcon = document.querySelector('.navbar-nav .nav-item.dropdown .fa-user, .navbar-nav .nav-item.dropdown .far.fa-user');
  if (userIcon && userIcon.parentElement) {
    var link = userIcon.parentElement;
    var dropdown = link.parentElement ? link.parentElement.querySelector('.dropdown-menu .dropdown-header, .dropdown-menu .user-header p') : null;
    var labelText = dropdown ? dropdown.textContent.trim().split('\n')[0].trim() : '';
    if (!labelText) {
      var userLink = link.parentElement ? link.parentElement.querySelector('a[href*="password_change"], a[href*="user"]') : null;
      labelText = userLink ? 'Signed in: Admin' : 'Admin';
    }
    var badge = document.createElement('span');
    badge.className = 'mk-admin-user-label ms-2';
    badge.textContent = labelText;
    link.appendChild(badge);
  }
});
