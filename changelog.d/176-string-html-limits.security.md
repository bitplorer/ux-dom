- **Security (breaking): string HTML has limits.** One string may hold 1,048,576
  characters, 50,000 elements and 512 open elements; over that it raises
  `HtmlTooLarge` with the setting to change. An app raises a limit with
  `ux_dom.response.configure_html_limits(...)`. Trees, `raw()` and `Markup` have
  no limit.
