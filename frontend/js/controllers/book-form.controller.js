/**
 * BookFormController - used by both /books/new and /books/:id/edit.
 * If the URL has an :id we are editing, otherwise we are adding.
 */
angular.module('libraryApp')
  .controller('BookFormController', ['$routeParams', '$location', 'BookService', 'CATEGORIES',
    function ($routeParams, $location, BookService, CATEGORIES) {
      var vm = this;

      vm.categories = CATEGORIES;
      vm.isEdit = !!$routeParams.id;
      vm.minYear = 1900;
      vm.maxYear = new Date().getFullYear();   // business rule: 1900 .. current year
      vm.book = { title: '', author: '', category: '', published_year: null };
      vm.loading = false;
      vm.loadFailed = false;
      vm.saving = false;
      vm.error = null;

      // The id of the book being edited. It is set only after the book loads
      // successfully, and is the id used when saving (never the raw URL value).
      var bookId = null;

      // When editing, check the id in the URL, then load the existing book into the form
      if (vm.isEdit) {
        // Only positive whole numbers are valid ids (rejects "abc", "0", "-1", "1.5", ...)
        if (!/^[1-9]\d*$/.test($routeParams.id)) {
          vm.error = 'Invalid book id "' + $routeParams.id + '".';
          vm.loadFailed = true;   // hide the form and don't call the API
        } else {
          loadBook($routeParams.id);
        }
      }

      /** Fetch the book from the API and put it into the form. */
      function loadBook(id) {
        vm.loading = true;
        BookService.get(id)
          .then(function (book) {
            vm.book = book;
            bookId = book.id;
          })
          .catch(function (response) {
            vm.error = response.status === 404
              ? 'Book #' + id + ' does not exist.'
              : BookService.errorMessage(response);
            vm.loadFailed = true;   // hide the form
          })
          .finally(function () {
            vm.loading = false;
          });
      }

      /** Save button. `form` is the AngularJS form controller from the view. */
      vm.save = function (form) {
        form.$setSubmitted();   // makes all inline errors visible
        if (form.$invalid) {
          return;               // don't call the API until the form is valid
        }

        // Safety check: in edit mode only save if a real book was loaded
        if (vm.isEdit && !bookId) {
          return;
        }

        // Only send the fields the API accepts (never the id - it comes from the loaded book)
        var payload = {
          title: vm.book.title,
          author: vm.book.author,
          category: vm.book.category || null,
          published_year: vm.book.published_year
        };

        var request = vm.isEdit
          ? BookService.update(bookId, payload)
          : BookService.create(payload);

        vm.saving = true;
        vm.error = null;

        request
          .then(function () {
            $location.path('/books');   // back to the list
          })
          .catch(function (response) {
            // e.g. a 400 from the backend validation
            vm.error = BookService.errorMessage(response);
          })
          .finally(function () {
            vm.saving = false;
          });
      };

      vm.cancel = function () {
        $location.path('/books');
      };
    }]);
