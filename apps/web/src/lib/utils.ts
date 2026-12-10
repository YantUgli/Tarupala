import { createCn } from "cn/config";

// Teach the class merger our custom type scale, otherwise `text-metric` is treated as a
// colour and dropped when combined with `text-primary`.
export const cn = createCn({
  extend: {
    classGroups: {
      "font-size": [
        {
          text: [
            "display",
            "metric",
            "metric-sm",
            "message-lg",
            "title",
            "title-mobile",
            "heading",
            "body-lg",
            "body",
            "label",
            "badge",
            "stage-display",
            "stage-metric",
            "stage-metric-sm",
            "stage-message-lg",
            "stage-title",
            "stage-heading",
            "stage-alert-title",
            "stage-body-lg",
            "stage-body",
            "stage-label",
            "stage-badge",
          ],
        },
      ],
    },
  },
});
