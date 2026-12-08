/**
 * MemberListController - the /members screen.
 * Handles search, category filter, sorting, pagination, borrow / return and delete.
 * Filtering, sorting and paging all happen on the server; this controller only
 * keeps track of the current choices and asks the API for the matching page.
 */
angular.module('libraryApp')
  .controller('MemberListController', ['BookService',
    function (BookService) {
      var vm = this;

      vm.members = [];
      vm.loading = false;
      vm.error = null;
      vm.message = null;            // short success message, e.g. "Members deleted"
      

      /** Load the current page from the API using the applied filters and sort. */
      vm.loadMembers = function () {
        vm.loading = true;
        vm.error = null;

        BookService.list(params)
          .then(function (result) {
            vm.members = result;
          })
          .catch(function (response) {
            vm.error = BookService.errorMessage(response);
          })
          .finally(function () {
            vm.loading = false;
          });
      };

      // Load the list when the screen opens
      vm.loadMembers();
    }]);
