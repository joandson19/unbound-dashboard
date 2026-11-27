# Security

Do not expose the Unbound control interface or dashboard API publicly. Use an authenticated TLS reverse proxy or SSH tunnel. The collector account has administrative control socket access; the API account must not. Report vulnerabilities privately using GitHub private vulnerability reporting if enabled, or request a private channel without publishing exploit details. This is experimental software.
