# LostLink Staff Lens Bridge

This Manifest V3 extension is a managed-workstation boundary for staff-authorized Google Lens tasks. It is not an owner feature and it is not a general web scraper. It is an extension shell until the backend provides encrypted staff-selected attachment storage and the task-bound private image-download route described below.

## Local test

1. Run the backend and frontend locally.
2. Open `chrome://extensions`, enable Developer mode, choose **Load unpacked**, and select this directory.
3. After implementing the private image route, on a staff page render a short-lived task element:

```html
<div data-lostlink-lens-task data-task-id="task-id-from-api" data-task-token="short-lived-token-from-api" data-image-url="/staff/private-images/selected-image"></div>
```

The extension is intended to download only that selected image, open the authenticated Chrome Lens session, and post a normalized bundle to `/api/staff/lens/results`. It does not retain raw Lens pages or private group messages. It must return `UNAVAILABLE` if the task-bound image cannot be retrieved or Lens UI selectors change.

If Lens selectors change, the content script returns `UNAVAILABLE`. It never invents fields. The backend applies the measured per-field threshold before a value can influence matching.

For production, replace the demo staff headers in `background.js` with the institution's authenticated staff session and restrict `host_permissions` to the school-owned LostLink origin.
