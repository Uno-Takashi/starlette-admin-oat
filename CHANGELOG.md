# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/), the versions follow
[Semantic Versioning](https://semver.org/). Only a major version changes what the
[public interface](https://github.com/Uno-Takashi/starlette-admin-oat/blob/main/specs/001-oat-theme/contracts/public-api.md) promises.

## 1.0.0 (2026-12-27)

### Changed

- The files of the theme are in a folder of their own, `static/starlette_admin_oat/`. A `css/theme.css` in the
  `static_dir` of an application does not replace the theme's any more. To replace it on purpose, put the file at
  `starlette_admin_oat/css/theme.css` in that folder
- starlette-admin 2 is not accepted any more: the interface for themes belongs to version 1
- An error about an option says which one it is, such as `tokens['light']['card']: 'blu' is not a CSS colour.`

### Fixed

- The menu for the colour scheme also works in browsers that refuse to store the choice. It then lasts until the next
  page
- The menu shows the colour scheme that was chosen in another window, and a page that the browser kept ("Back") is up
  to date again
- On a phone the menu closes with a click on a link and when the Tab key leaves it, and takes the keyboard focus when
  it opens
- A page on paper has no empty column for the menu, and a page with the dark scheme prints dark text on white
- Icons, switches, badges and filled buttons are printed, and icons, checkboxes and switches can be seen in the
  contrast themes of a system ("forced colours")
- Several `StatWidget`s with charts stay in one row, also after the window became smaller. On a phone two share a row
- `StatWidget(color=…)` and the classes `text-…` take all colour names of Tabler, such as `azure` and `purple`, and
  `secondary`. `btn-info`, `btn-warning` and the buttons `btn-outline-…` have a style
- The small chart of a `StatWidget` has the colour of its text in every notation, and follows the colour scheme
- Titles of the axes, rings and heat maps of a chart can be read on a dark page
- Words that a search has found can be read on a dark page
- The box for all rows of a list shows when only some of them are selected
- A boolean in the JSON editor has its checkbox
- Buttons of a chart no longer lie over the top bar, and the block `page_footer` is below the content
- With a light accent such as `lime` or `amber`, links can be read in the light scheme, and the text of a button under
  the pointer with every accent
- With a colour such as `yellow` as the base, quiet text can be read
- A wrong number in a colour, a word that is no colour, `None` and other wrong types in `tokens` raise a `ThemeError`
- The menus and dialogs of TinyMCE and of the JSON editor have the colours of the page
- The button that closes a dialog or a message shows the keyboard focus
- In the contrast themes of a system, the current entry of the menu, the current page and tab, the marked entry of a
  list and the chosen day of a calendar can be told, and the icons of the JSON editor and the arrow of a group in the
  menu can be seen
- The link around a picture and the search field of the JSON editor show the keyboard focus
- In a narrow window the page numbers of a list, long buttons of a form and the names of language and time zone in the
  top bar no longer run out of the card or the page. The names are hidden below 1024 px, and a title that is too long
  ends with "…"
- A `<table class="table">` of an own page is no wider than its card
- A `badge` of an own page has a colour with `bg-success`, `bg-info`, `bg-warning`, `bg-danger`, `text-bg-info` and
  `text-bg-warning` too. The text of `text-bg-primary` can be read with every accent
- On paper, the text in TinyMCE is dark also when the page is
- A text in the block `sidebar_footer` has the size and the edge of the menu
- On a phone a screen reader no longer goes on into the page behind the open menu
- A `badge` with a name of Tabler that has no colour here, such as `bg-secondary` or `bg-green`, can also be read with
  `text-white`, and `text-white` on a background of your own is white in the dark scheme too
- A link in a list shows the keyboard focus
- In the contrast themes of a system, checkboxes, radio buttons and switches of an own page and the checkboxes in the
  JSON editor show whether they are on
- The arrows that fold a JSON value in a list or on a detail page can be seen in the light scheme too, and show the
  keyboard focus

## 0.1.1 (2026-12-26)

- With reduced motion, the menu on phones appears at once. In Safari it could take up to a second

## 0.1.0 (2026-12-26)

The first version.

- Theme for all pages of starlette-admin 1.0.5, on Oat UI 1.1.1, light and dark
- Python 3.11 to 3.15
- Chrome, Firefox and Safari
- Options for the accent and base colours, the corner radius, single tokens and a fixed colour scheme
- Lucide icons, also for the menu of an application
- All languages of starlette-admin
- A preview of the example as static pages
