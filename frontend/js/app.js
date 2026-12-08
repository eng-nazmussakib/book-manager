/**
 * Main AngularJS module and route configuration.
 */
angular.module('libraryApp', ['ngRoute'])

  // Base URL of the Flask API. Change this if the backend runs elsewhere.
  .constant('API_URL', 'http://localhost:5000/api')

  // Categories shown in the filter and in the form dropdown.
  .constant('CATEGORIES', ['Fiction', 'Science', 'History', 'Technology', 'Biography', 'Other'])

  .config(['$routeProvider', function ($routeProvider) {
    $routeProvider
      .when('/books', {
        templateUrl: 'views/book-list.html',
        controller: 'BookListController',
        controllerAs: 'vm'
      })
      // The same form screen is used for both "add" and "edit"
      .when('/books/new', {
        templateUrl: 'views/book-form.html',
        controller: 'BookFormController',
        controllerAs: 'vm'
      })
      .when('/books/:id/edit', {
        templateUrl: 'views/book-form.html',
        controller: 'BookFormController',
        controllerAs: 'vm'
      })
      .when('/members', {
        templateUrl: 'views/member-list.html',
        controller: 'MemberListController',
        controllerAs: 'vm'
      })
      .when('/members/new', {
        templateUrl: 'views/member-form.html',
        controller: 'MemberFormController',
        controllerAs: 'vm'
      })
      .otherwise({ redirectTo: '/books' });
  }]);
