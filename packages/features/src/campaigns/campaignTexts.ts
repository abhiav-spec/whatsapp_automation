// The short names of the backend, in simple words.

export const PAUSED_BECAUSE: Record<string, string> = {
  paused_by_user: "Somebody of your team paused it.",
  template_problem: "Meta does not allow the template at the moment. Wait, or cancel and use another template.",
  template_changed: "The template was changed at Meta. Cancel this campaign and make a new one.",
  unknown_error: "Meta gave an error that we do not know. Look at the report before you go on.",
};

export const SKIPPED_BECAUSE: Record<string, string> = {
  opted_out: "the customer said STOP",
  no_consent: "the customer did not agree",
  weekly_limit: "the customer already got enough offers this week",
  campaign_cancelled: "the campaign was cancelled",
  contact_erased: "the customer was erased",
  test_expired: "the test message waited too long",
  template_problem: "Meta does not allow the template",
  template_changed: "the template was changed",
  already_sent: "it was sent already",
};

export const PREVIEW_PROBLEMS: Record<string, string> = {
  template_problem: "This template cannot be used now. Choose another one.",
  missing_variables: "Fill every gap in the message.",
  no_audience: "Choose the customers.",
  no_customers: "None of these customers can get an offer now.",
};
