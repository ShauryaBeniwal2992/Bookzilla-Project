# API Documentation

This document outlines the API endpoints available in the Cinema Pro application.

## Authentication

### Login
- **URL**: `/auth/login`
- **Method**: `POST`
- **Description**: Authenticates a user and returns a JWT token.
- **Request Body**:
  ```json
  {
    "username": "user123",
    "password": "password123"
  }
  ```
- **Response**:
  - `200 OK`: Returns user details and sets a secure `token` cookie.
  - `401 Unauthorized`: Invalid credentials.

### Register
- **URL**: `/auth/register`
- **Method**: `POST`
- **Description**: Registers a new user.
- **Request Body**:
  ```json
  {
    "username": "newuser",
    "password": "password123",
    "email": "user@example.com",
    "name": "John Doe"
  }
  ```

## Movies & Showtimes

### Get Seats
- **URL**: `/api/showtime/<showtime_id>/seats`
- **Method**: `GET`
- **Description**: Retrieves the seat layout and availability for a specific showtime.
- **Response**:
  ```json
  [
    {
      "id": "A1",
      "type": "vip",
      "row": "A",
      "number": 1,
      "price": 650.0,
      "is_booked": false,
      "color": "#C084FC"
    },
    ...
  ]
  ```

## Bookings

### Create Booking
- **URL**: `/api/book`
- **Method**: `POST`
- **Auth Required**: Yes
- **Description**: Creates a new booking for selected seats.
- **Request Body**:
  ```json
  {
    "showtime_id": 1,
    "seat_ids": ["A1", "A2"],
    "use_loyalty": true
  }
  ```
- **Response**:
  - `200 OK`: Booking successful.
  - `400 Bad Request`: Invalid data or seats not found.
  - `409 Conflict`: Seats already booked.

### Get User Bookings
- **URL**: `/api/bookings`
- **Method**: `GET`
- **Auth Required**: Yes
- **Description**: Retrieves a paginated list of the current user's bookings.
- **Parameters**:
  - `page` (int, optional): Page number (default: 1)
  - `per_page` (int, optional): Items per page (default: 10)

## Real-time Events (Socket.IO)

### Booking Confirmed
- **Event**: `booking_confirmed`
- **Description**: Emitted when a booking is successfully created to update seat availability for other users in real-time.
- **Data**:
  ```json
  {
    "showtime_id": 1,
    "seat_ids": ["A1", "A2"],
    "booking_id": "BK2023..."
  }
  ```
