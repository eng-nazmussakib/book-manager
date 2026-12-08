/**
 * BookService - the ONLY place that talks to the backend API.
 * Controllers call these functions instead of using $http directly.
 *
 * Every function returns a promise that resolves with the response data
 * (the book or list of books), so controllers don't deal with HTTP details.
 */
angular.module('libraryApp')
  .factory('BookService', ['$http', 'API_URL', function ($http, API_URL) {

    // Pull the JSON body out of a successful $http response
    function getData(response) {
      return response.data;
    }

    return {
      // GET /api/books?search=&category=&sort=&page=&page_size=
      // Resolves with { items: [...], page, page_size, total, pages }
      list: function (params) {
        return $http.get(API_URL + '/books', { params: params }).then(getData);
      },

      // GET /api/books/:id
      get: function (id) {
        return $http.get(API_URL + '/books/' + id).then(getData);
      },

      // POST /api/books
      create: function (book) {
        return $http.post(API_URL + '/books', book).then(getData);
      },

      // PUT /api/books/:id
      update: function (id, book) {
        return $http.put(API_URL + '/books/' + id, book).then(getData);
      },

      // DELETE /api/books/:id  (204, no body)
      remove: function (id) {
        return $http.delete(API_URL + '/books/' + id);
      },

      // POST /api/books/:id/borrow
      borrow: function (id, memberId) {
        return $http.post(API_URL + '/books/' + id + '/borrow', { member_id: memberId })
          .then(getData);
      },

      // POST /api/books/:id/return
      returnBook: function (id) {
        return $http.post(API_URL + '/books/' + id + '/return').then(getData);
      },

      // GET /api/members
      memberList: function () {
        return $http.get(API_URL + '/members').then(getData);
      },

      // POST /api/members
      createMember: function (member) {
        return $http.post(API_URL + '/members', member).then(getData);
      },

      /**
       * Turn a failed $http response into a message we can show the user.
       * The API sends {"error": "..."}; status -1 means the server could not be reached.
       */
      errorMessage: function (response) {
        if (response && response.data && response.data.error) {
          return response.data.error;
        }
        if (response && response.status === -1) {
          return 'Cannot reach the server. Is the backend running on ' + API_URL + '?';
        }
        return 'Something went wrong. Please try again.';
      }
    };
  }]);
