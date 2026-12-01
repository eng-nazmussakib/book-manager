/**
 * Runs before every test file.
 *
 * Jest runs in Node, and jsdom gives it a fake browser (window, document),
 * so we can load AngularJS and our app files without a real browser.
 */

// angular-mocks only creates its module() / inject() helpers when it detects a
// Jasmine or Mocha test runner. Jest has the same beforeEach/afterEach globals,
// so we just tell angular-mocks it is running under Mocha.
window.mocha = true;

require('angular');          // sets window.angular
require('angular-route');
require('angular-mocks');    // adds angular.mock.module, angular.mock.inject, $httpBackend

// Load the app in the same order as index.html
require('../js/app.js');
require('../js/services/book.service.js');
require('../js/controllers/book-list.controller.js');
require('../js/controllers/book-form.controller.js');

// When the app starts, ngRoute redirects to /books and tries to download
// views/book-list.html over $http. In tests $httpBackend is fake, so that
// download would show up as an "unexpected request". Putting empty templates
// in the template cache means ngRoute never needs to download them.
angular.module('libraryApp').run(['$templateCache', function ($templateCache) {
  $templateCache.put('views/book-list.html', '');
  $templateCache.put('views/book-form.html', '');
}]);
