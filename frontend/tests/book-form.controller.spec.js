/**
 * Unit tests for BookFormController (add + edit screen).
 */
describe('BookFormController', function () {
  var $controller, $httpBackend, $location, API_URL;

  // A minimal stand-in for the AngularJS form object the view passes to vm.save()
  function fakeForm(invalid) {
    return { $invalid: invalid, $setSubmitted: jest.fn() };
  }

  beforeEach(angular.mock.module('libraryApp'));

  beforeEach(angular.mock.inject(function (_$controller_, _$httpBackend_, _$location_, _API_URL_) {
    $controller = _$controller_;
    $httpBackend = _$httpBackend_;
    $location = _$location_;
    API_URL = _API_URL_;
  }));

  afterEach(function () {
    $httpBackend.verifyNoOutstandingExpectation();
    $httpBackend.verifyNoOutstandingRequest();
  });

  test('an invalid id in the URL shows an error and makes no API call', function () {
    var vm = $controller('BookFormController', { $routeParams: { id: 'abc' } });

    expect(vm.error).toBe('Invalid book id "abc".');
    expect(vm.loadFailed).toBe(true);
  });

  test('an unknown id shows "does not exist"', function () {
    $httpBackend.expectGET(API_URL + '/books/999').respond(404, { error: 'Book not found' });
    var vm = $controller('BookFormController', { $routeParams: { id: '999' } });
    $httpBackend.flush();

    expect(vm.error).toBe('Book #999 does not exist.');
    expect(vm.loadFailed).toBe(true);
  });

  test('does not call the API when the form is invalid', function () {
    var vm = $controller('BookFormController', { $routeParams: {} });
    var form = fakeForm(true);

    vm.save(form);

    expect(form.$setSubmitted).toHaveBeenCalled();   // makes the inline errors visible
  });

  test('add: POSTs the book and returns to the list', function () {
    var vm = $controller('BookFormController', { $routeParams: {} });
    vm.book = { title: 'Dune', author: 'Frank Herbert', category: 'Fiction', published_year: 1965 };

    $httpBackend.expectPOST(API_URL + '/books', vm.book).respond(201, { id: 1 });
    vm.save(fakeForm(false));
    $httpBackend.flush();

    expect($location.path()).toBe('/books');
  });

  test('edit: PUTs to the loaded book id and shows API validation errors', function () {
    var book = { id: 7, title: 'Dune', author: 'Frank Herbert', category: 'Fiction', published_year: 1965 };
    $httpBackend.expectGET(API_URL + '/books/7').respond(200, book);
    var vm = $controller('BookFormController', { $routeParams: { id: '7' } });
    $httpBackend.flush();

    vm.book.published_year = 1800;
    $httpBackend.expectPUT(API_URL + '/books/7')
      .respond(400, { error: 'Published year must be between 1900 and 2026' });
    vm.save(fakeForm(false));
    $httpBackend.flush();

    expect(vm.error).toContain('Published year must be between');
    expect(vm.saving).toBe(false);
  });
});
