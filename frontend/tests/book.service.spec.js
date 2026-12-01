/**
 * Unit tests for BookService.
 * $httpBackend (from angular-mocks) fakes the API, so no server is needed.
 */
describe('BookService', function () {
  var BookService, $httpBackend, API_URL;

  beforeEach(angular.mock.module('libraryApp'));

  beforeEach(angular.mock.inject(function (_BookService_, _$httpBackend_, _API_URL_) {
    BookService = _BookService_;
    $httpBackend = _$httpBackend_;
    API_URL = _API_URL_;
  }));

  // Fails the test if a request was expected but never made, or made but not expected
  afterEach(function () {
    $httpBackend.verifyNoOutstandingExpectation();
    $httpBackend.verifyNoOutstandingRequest();
  });

  test('list() sends the query params and resolves with the response body', function () {
    var page = { items: [{ id: 1, title: 'Dune' }], page: 2, page_size: 10, total: 11, pages: 2 };
    $httpBackend.expectGET(API_URL + '/books?page=2&search=dune').respond(200, page);

    var result;
    BookService.list({ search: 'dune', page: 2 }).then(function (data) { result = data; });
    $httpBackend.flush();   // send the fake response now

    expect(result).toEqual(page);
  });

  test('borrow() posts the borrower name', function () {
    $httpBackend.expectPOST(API_URL + '/books/5/borrow', { borrower_name: 'Alice' })
      .respond(200, { id: 5, is_borrowed: true });

    BookService.borrow(5, 'Alice');
    $httpBackend.flush();
  });

  describe('errorMessage()', function () {
    test('uses the "error" field from the API', function () {
      expect(BookService.errorMessage({ status: 409, data: { error: 'Already borrowed' } }))
        .toBe('Already borrowed');
    });

    test('explains when the server cannot be reached (status -1)', function () {
      expect(BookService.errorMessage({ status: -1, data: null })).toContain('Cannot reach the server');
    });

    test('falls back to a generic message', function () {
      expect(BookService.errorMessage({ status: 500, data: '<html>' })).toBe('Something went wrong. Please try again.');
    });
  });
});
