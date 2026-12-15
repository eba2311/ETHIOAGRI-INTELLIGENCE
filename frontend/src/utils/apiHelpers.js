export const extractList = (data, keys = []) => {
  if (Array.isArray(data)) return data;
  if (!data || typeof data !== 'object') return [];
  for (const key of keys) {
    if (Array.isArray(data[key])) return data[key];
  }
  if (Array.isArray(data.items)) return data.items;
  return [];
};

export const errorMessage = (err, fallback = 'Request failed') => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || item.message || JSON.stringify(item)).join('; ');
  }
  return err?.response?.data?.message || err?.message || fallback;
};

export const todayPlus = (days = 14) => {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return date.toISOString().slice(0, 10);
};

export const fetchAllPaginated = async ({
  api,
  path,
  params = {},
  itemsKeys = ['items'],
  mode = 'offset',
  pageSize = 100,
}) => {
  const all = [];
  let page = 1;

  while (true) {
    const response = mode === 'pages'
      ? await api.get(path, { params: { ...params, page, page_size: pageSize } })
      : await api.get(path, { params: { ...params, skip: (page - 1) * pageSize, limit: pageSize } });

    const data = response.data;
    const items = extractList(data, itemsKeys);
    all.push(...items);

    const total = Number(data?.total ?? data?.count ?? 0);
    const hasMoreFromMeta = data?.has_next === true;
    const hasMoreByCount = total > 0 && all.length < total;
    const hasMoreByFullPage = items.length === pageSize;
    if (!hasMoreFromMeta && !hasMoreByCount && !hasMoreByFullPage) break;
    page += 1;
  }

  return all;
};
