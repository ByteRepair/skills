# Showing a Theme as a Card

When a theme is chosen, or a custom one is made for review, call `show_card` with skill `theme-factory`, card `theme` and `data` taken from the theme's file:

```json
{
  "name": "Arctic Frost",
  "summary": "Cool and crisp winter-inspired theme",
  "colors": [
    {"name": "Ice Blue", "hex": "#d4e4f7"},
    {"name": "Steel Blue", "hex": "#4a6fa5"},
    {"name": "Silver", "hex": "#c0c0c0"},
    {"name": "Crisp White", "hex": "#fafafa"}
  ],
  "fonts": {"headers": "DejaVu Sans Bold", "body": "DejaVu Sans"}
}
```

Write each `hex` as `#rrggbb`. The card shows the colours and fonts, so don't list them again in your reply.
