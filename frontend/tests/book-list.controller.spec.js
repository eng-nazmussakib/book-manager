/**
 * Unit tests for BookListController.
 * The real BookService is used; only the HTTP layer is faked with $httpBackend.
 */
describe('BookListController', function () {
  var $controller, $httpBackend, API_URL;

  // Build a fake API page response
  function pageOf(items, page, pages, total) {
    return { items: items, page: page, page_size: 10, pages: pages, total: total };
  }

  var dune = { id: 1, title: 'Dune', is_borrowed: false };

  beforeEach(angular.mock.module('libraryApp'));

  beforeEach(angular.mock.inject(function (_$controller_, _$httpBackend_, _API_URL_) {
    $controller = _$controller_;
    $httpBackend = _$httpBackend_;
    API_URL = _API_URL_;
  }));

  afterEach(function () {
    $httpBackend.verifyNoOutstandingExpectation();
    $httpBackend.verifyNoOutstandingRequest();
  });

  // Matches GET /api/books with any query string
  function listUrl() {
    return new RegExp('^' + API_URL.replace(/[.]/g, '\\.') + '/books\\?');
  }

  // Create the controller and answer its first "load the list" request
  function createController(firstPage) {
    $httpBackend.expectGET(listUrl()).respond(200, firstPage || pageOf([dune], 1, 1, 1));
    var vm = $controller('BookListController');
    $httpBackend.flush();
    return vm;
  }

  test('loads the first page when the screen opens', function () {
    var vm = createController(pageOf([dune], 1, 3, 25));

    expect(vm.books).toEqual([dune]);
    expect(vm.total).toBe(25);
    expect(vm.pages).toBe(3);
    expect(vm.loading).toBe(false);
  });

  test('Filter button sends search + category and goes back to page 1', function () {
    var vm = createController(pageOf([dune], 1, 3, 25));
    vm.page = 3;
    vm.filters = { search: 'dune', category: 'Fiction' };

    $httpBackend.expectGET(API_URL + '/books?category=Fiction&page=1&page_size=10&search=dune&sort=title')
      .respond(200, pageOf([dune], 1, 1, 1));
    vm.applyFilters();
    $httpBackend.flush();

    expect(vm.page).toBe(1);
  });

  test('goToPage ignores pages outside the range', function () {
    var vm = createController(pageOf([dune], 1, 2, 11));

    vm.goToPage(0);
    vm.goToPage(3);
    // No request expected: verifyNoOutstandingRequest in afterEach proves nothing was sent
    expect(vm.page).toBe(1);
  });

  test('does not call the API when the borrower name is empty', function () {
    var vm = createController();
    vm.startBorrow(dune);
    vm.borrowerName = '   ';

    vm.confirmBorrow();

    expect(vm.borrowing).toBe(dune);   // modal stays open
  });

  test('shows the API error message when delete fails', function () {
    var vm = createController();
    vm.askDelete(dune);

    $httpBackend.expectDELETE(API_URL + '/books/1')
      .respond(409, { error: 'Cannot delete a borrowed book. Mark it as returned first.' });
    vm.confirmDelete();
    $httpBackend.flush();

    expect(vm.error).toBe('Cannot delete a borrowed book. Mark it as returned first.');
    expect(vm.deleting).toBe(null);    // modal closed
    expect(vm.loading).toBe(false);
  });

  test('steps back a page when the last book on the last page is deleted', function () {
    var vm = createController(pageOf([dune], 1, 2, 11));
    vm.page = 2;

    // Page 2 is now empty and only 1 page exists -> controller should load page 1
    $httpBackend.expectGET(/page=2/).respond(200, pageOf([], 2, 1, 10));
    $httpBackend.expectGET(/page=1/).respond(200, pageOf([dune], 1, 1, 10));
    vm.loadBooks();
    $httpBackend.flush();

    expect(vm.page).toBe(1);
    expect(vm.books).toEqual([dune]);
  });
});
