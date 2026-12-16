## MODIFIED Requirements

### Requirement: Paths
The application SHALL serve everything from the site's root: its views, `/accounts/login/`, `/accounts/logout/` and `/accounts/password/`, the admin at `/admin/`, and its static files at `/static/`. `/` shows the lab's overview (lab-overview "Overview page"). Any other path answers 404, `/lab`, `/lab/` and every path below it and `/analytics/` included; Django's own redirects stay, such as a missing trailing slash and the admin's sign-in.

#### Scenario: Entry and outside paths
- **WHEN** a test client requests `/`, `/summary/`, `/lab`, `/lab/`, `/lab/tasks/`, `/tasks/` and `/analytics/`
- **THEN** the first answers 200 with a `section.lab-overview` and the others answer 404
