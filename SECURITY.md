# Security Notes

## CSRF (Cross-site request forgery) Prevention

A forged request is when a site you visit makes this site (Drizzlebooru) do
something on your behalf, like delete a post, while your browser automatically
presents your login.

Every form on the site carries a hidden security token (hidden HTML csrf_token
element). The token is tied to your session, and the server rejects any
state-changing request that lacks a matching token. A malicious site cannot see
your token, so its forged requests fail.

The login cookie is marked so browsers do not send it on requests coming from
other sites (cross-site requests).

## Login Cookie Settings

The login lives in a single cookie set by the server and stored by your
browser.

The HttpOnly flag keeps scripts on any page from reading the cookie. That
blocks the common attack where a page steals your login and sends it somewhere
else.

The Secure flag means the browser, by default, only sends the cookie over
encrypted connections, so it cannot be intercepted on a plain one. Turn this
off only for local testing without encryption, as the container setup does.

With SameSite in strict mode, the browser never sends the cookie on requests
coming from other sites. Forged requests therefore arrive without your login,
blocked at the browser level.

The cookie dies with the browser session: it is discarded when the browser
closes.

## Cookie Leaking

Anyone who obtains the cookie can use your account until the victim's browser
session ends or the secret key is rotated. They can upload, edit, and delete
posts as you. If your account is an admin, they can also edit the tags of, or
delete, any other user's posts.

Because scripts cannot read the cookie, leaks mainly come from three places:

- An unencrypted connection, where the cookie is visible to anyone on the
network. This is why the Secure setting is on by default.

- A computer or browser profile shared with, or accessed by, someone else. Log
out when you are done on a shared machine. Note that logging out only removes
the cookie from your browser; a leaked copy stays valid until the browser
session ends or the key is rotated.

- Server or network equipment that logs full requests. Keeping the site behind
encryption limits what such logs can capture.

To cut off a leaked cookie immediately, change the secret key and restart the
app. Every existing cookie becomes invalid at once, and all users must log in
again.

In the container setup a fresh key is generated on every start, so restarting
the container is enough. For a local installation, set a new SECRET_KEY value
in the .env file and restart the app.
