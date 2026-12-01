/**
 * BookListController - the /books screen.
 * Handles search, category filter, sorting, pagination, borrow / return and delete.
 * Filtering, sorting and paging all happen on the server; this controller only
 * keeps track of the current choices and asks the API for the matching page.
 */
angular.module('libraryApp')
  .controller('BookListController', ['BookService', 'CATEGORIES',
    function (BookService, CATEGORIES) {
      var vm = this;

      vm.books = [];
      vm.categories = CATEGORIES;
      vm.filters = { search: '', category: '' };   // bound to the search box and dropdown
      vm.appliedFilters = { search: '', category: '' };  // what the list is currently filtered by
      vm.sortBy = 'title';          // sent to the API as ?sort=

      // Pagination state. page/pages/total come back from the API.
      vm.page = 1;
      vm.pageSize = 10;
      vm.pages = 1;
      vm.total = 0;
      vm.loading = false;
      vm.error = null;
      vm.message = null;            // short success message, e.g. "Book deleted"

      // Book currently being borrowed (shows the "borrower name" box)
      vm.borrowing = null;
      vm.borrowerName = '';

      // Book waiting for delete confirmation (shows the delete modal)
      vm.deleting = null;

      /**
       * Filter button: remember the chosen search/category and reload.
       * We keep a copy so that reloading after borrow/return/delete uses the
       * filters that were applied, not text typed in the box but not yet applied.
       */
      vm.applyFilters = function () {
        vm.appliedFilters = angular.copy(vm.filters);
        vm.message = null;
        vm.page = 1;                // new filter -> start from the first page
        vm.loadBooks();
      };

      /** Sort dropdown changed: reload from page 1 in the new order. */
      vm.changeSort = function () {
        vm.page = 1;
        vm.loadBooks();
      };

      /** Previous / Next / page number buttons. */
      vm.goToPage = function (page) {
        if (page < 1 || page > vm.pages || page === vm.page) {
          return;
        }
        vm.page = page;
        vm.loadBooks();
      };

      /** Page numbers for the pagination bar, e.g. [1, 2, 3]. */
      vm.pageNumbers = function () {
        var numbers = [];
        for (var i = 1; i <= vm.pages; i++) {
          numbers.push(i);
        }
        return numbers;
      };

      /** Load the current page from the API using the applied filters and sort. */
      vm.loadBooks = function () {
        vm.loading = true;
        vm.error = null;

        var params = {
          search: vm.appliedFilters.search,
          category: vm.appliedFilters.category,
          sort: vm.sortBy,
          page: vm.page,
          page_size: vm.pageSize
        };

        BookService.list(params)
          .then(function (result) {
            // If the last book on the last page was deleted, that page no longer
            // exists - step back to the new last page and load it instead.
            if (result.items.length === 0 && vm.page > result.pages) {
              vm.page = result.pages;
              vm.loadBooks();
              return;
            }
            vm.books = result.items;
            vm.total = result.total;
            vm.pages = result.pages;
            vm.page = result.page;
          })
          .catch(function (response) {
            vm.error = BookService.errorMessage(response);
          })
          .finally(function () {
            vm.loading = false;
          });
      };

      /** Step 1 of borrowing: open the box that asks for the borrower's name. */
      vm.startBorrow = function (book) {
        vm.borrowing = book;
        vm.borrowerName = '';
        vm.message = null;
      };

      vm.cancelBorrow = function () {
        vm.borrowing = null;
      };

      /** Step 2 of borrowing: send the name to the API. */
      vm.confirmBorrow = function () {
        if (!vm.borrowerName || !vm.borrowerName.trim()) {
          return; // the view shows "Name is required"
        }
        var book = vm.borrowing;
        runAction(BookService.borrow(book.id, vm.borrowerName.trim()),
          '"' + book.title + '" borrowed by ' + vm.borrowerName.trim());
        vm.borrowing = null;
      };

      vm.returnBook = function (book) {
        runAction(BookService.returnBook(book.id), '"' + book.title + '" returned');
      };

      /** Delete button: open the confirmation modal. */
      vm.askDelete = function (book) {
        vm.deleting = book;
        vm.message = null;
      };

      vm.cancelDelete = function () {
        vm.deleting = null;
      };

      /** "Delete" inside the modal: close the modal and call the API. */
      vm.confirmDelete = function () {
        var book = vm.deleting;
        vm.deleting = null;
        runAction(BookService.remove(book.id), '"' + book.title + '" deleted');
      };

      /**
       * Shared handling for borrow / return / delete:
       * show loading, show success or error, then reload the list.
       */
      function runAction(promise, successMessage) {
        vm.loading = true;
        vm.error = null;
        vm.message = null;

        promise
          .then(function () {
            vm.message = successMessage;
            vm.loadBooks();
          })
          .catch(function (response) {
            vm.error = BookService.errorMessage(response);
            vm.loading = false;
          });
      }

      // Load the list when the screen opens
      vm.loadBooks();
    }]);
