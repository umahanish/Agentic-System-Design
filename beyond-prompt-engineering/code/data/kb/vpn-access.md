# VPN access (policy IT-SEC-014)

Owner: Network team. Last reviewed: 2026-09-01.

- Every employee and contractor connects to internal systems through the Orbit Secure VPN client.
- The VPN requires multi-factor authentication (MFA) with the Orbit Authenticator app. SMS codes are not accepted.
- Contractors get VPN access for at most 90 days per approval. Their manager renews it in the access portal.
- If the VPN client shows error 809, the home router is blocking IPsec. Switch the client to "SSL fallback" mode in Settings > Connection.
- If the VPN client shows error 691, the password has expired. Reset it in the self-service portal first, then reconnect.
- Split tunnelling is turned off. All traffic goes through the VPN while it is connected.
- Lost or stolen laptops must be reported to the service desk within 1 hour so the device certificate can be revoked.
