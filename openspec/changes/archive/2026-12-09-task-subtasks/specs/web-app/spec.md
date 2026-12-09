## MODIFIED Requirements

### Requirement: Permissions
Pages that show data SHALL need no sign-in. Every page and action that changes data needs a signed-in user: a request without one, GET or POST, redirects to the sign-in page with `next` set to the requested path and changes nothing; a request for a form in a dialog leads the page it was made from to the sign-in page instead, with `next` set to that page's address, and a form saved in a dialog, or a sub-dialog's form requested from one, changes nothing and keeps the dialog with its input (Form dialogs). The admin needs staff status. The views offer no deletion but that of a task's subtasks and checklist items (task-tracker "Subtask forms"); staff delete everything else in the admin.

#### Scenario: Form without sign-in
- **WHEN** a test client that is not signed in requests and posts `/tasks/new/`
- **THEN** both redirect to `/accounts/login/?next=/tasks/new/` and no task exists
