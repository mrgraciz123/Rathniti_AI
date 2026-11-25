const messages = {
  LIVE: 'Verified live data is available.',
  DELAYED: 'Verified data is delayed.',
  STALE: 'Data is stale and is not suitable for live use.',
  UNAVAILABLE: 'Live operational data is unavailable.',
  UNKNOWN: 'Data source or validity could not be verified.',
};

export function availabilityMessage(status) {
  return messages[status] || messages.UNKNOWN;
}
