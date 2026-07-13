# Kudos System Specification

## Functional Requirements

### User Stories
1. As an authenticated user, I can select a colleague from a list.
2. As an authenticated user, I can write a 1–500 character appreciation message.
3. As a user, I can submit kudos that is stored with sender, recipient and timestamp.
4. As a user, I can view a paginated public feed of recent visible kudos.
5. As an administrator, I can hide or delete inappropriate kudos messages.
6. As an administrator, I can record a moderation reason.

### Acceptance Criteria
- Users must authenticate before accessing the dashboard.
- Users cannot send kudos to themselves.
- Empty messages and messages over 500 characters are rejected.
- Rapid duplicate submissions are rejected.
- The public feed only returns kudos where `is_visible = true`.
- Feed results are newest first and paginated.
- Only administrators can hide or delete kudos.
- Hiding records `moderated_by`, `moderated_at`, and `reason_for_moderation`.
- User-provided messages are rendered using template auto-escaping.
- The interface is responsive.

## Technical Design

### Database Schema

#### User
- `id`: integer primary key
- `name`: string, required
- `email`: string, unique, required
- `is_admin`: boolean, default false

#### Kudos
- `id`: integer primary key
- `sender_id`: foreign key to User
- `recipient_id`: foreign key to User
- `message`: string(500), required
- `is_visible`: boolean, default true
- `created_at`: datetime
- `moderated_by`: nullable foreign key to User
- `moderated_at`: nullable datetime
- `reason_for_moderation`: nullable string(500)

### API Endpoints
- `GET /api/users` — authenticated colleague list
- `POST /api/kudos` — create kudos
- `GET /api/kudos?page=1&per_page=10` — visible kudos feed
- `PATCH /api/admin/kudos/<id>/visibility` — admin-only visibility moderation
- `DELETE /api/admin/kudos/<id>` — admin-only permanent deletion

### Frontend Components
- Dashboard
  - Kudos form
  - Colleague selector
  - Message input and character limit
  - Paginated recent kudos feed
  - Admin moderation controls for administrators

### Security
- Session-based authentication.
- Role checks on moderation endpoints.
- Server-side validation for all kudos submissions.
- Jinja auto-escaping for user content.
- Duplicate submission protection.

### Performance
- Dictionary-backed ORM identity lookup and direct primary-key access.
- Database indexes on creation time and visibility.
- Paginated feed queries.
- Feed queries filter visibility in the database.

### Error Handling and Logging
- JSON endpoints return appropriate 400, 401, 403 and 404 errors.
- Server errors are logged by Flask.
- Validation failures return clear messages.

## Implementation Plan
1. Create Flask application and database models.
2. Add session authentication and demo users.
3. Implement kudos validation and creation.
4. Implement duplicate submission protection.
5. Implement paginated visible feed.
6. Implement admin moderation endpoints.
7. Build responsive dashboard.
8. Add unit tests for creation, validation, feed visibility and authorization.
9. Run the test suite.
10. Prepare repository files and deployment documentation.

## Testing Strategy
Use Python `unittest` with a temporary SQLite database. Test valid submissions, self-kudos rejection, duplicate rejection, hidden-feed filtering and admin authorization.

## Deployment Considerations
Use a production WSGI server and a managed relational database in production. Set a strong `SECRET_KEY` through environment configuration and disable Flask debug mode.
