/**
 * MemberFormController - used by both /members/new and /members/:id/edit.
 * If the URL has an :id we are editing, otherwise we are adding.
 */
angular.module('libraryApp')
  .controller('MemberFormController', ['$location', 'BookService',
    function ($location, BookService) {
      var vm = this;

      vm.member = { name: '', phone: '' };
      vm.loading = false;
      vm.loadFailed = false;
      vm.saving = false;
      vm.error = null;

      /** Save button. `form` is the AngularJS form controller from the view. */
      vm.save = function (form) {
        form.$setSubmitted();   // makes all inline errors visible
        if (form.$invalid) {
          return;               // don't call the API until the form is valid
        }

        // Only send the fields the API accepts (never the id - it comes from the loaded member)
        var payload = {
          title: vm.member.title,
          author: vm.member.author,
        };

        var request = BookService.createMember(payload);

        vm.saving = true;
        vm.error = null;

        request
          .then(function () {
            $location.path('/members');   // back to the list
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
        $location.path('/members');
      };
    }]);
