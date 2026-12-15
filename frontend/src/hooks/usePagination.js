/**
 * usePagination — Lightweight pagination state hook
 *
 * @param {object} options
 * @param {number} options.total      Total number of items
 * @param {number} [options.pageSize] Items per page (default 10)
 *
 * @returns {{
 *   page: number,
 *   totalPages: number,
 *   handlePageChange: (newPage: number) => void,
 *   skip: number,
 *   limit: number,
 * }}
 */

import { useState, useCallback, useMemo } from 'react';

function usePagination({ total = 0, pageSize = 10 } = {}) {
  const [page, setPage] = useState(1);

  const totalPages = useMemo(
    () => Math.max(1, Math.ceil(total / pageSize)),
    [total, pageSize]
  );

  const handlePageChange = useCallback(
    (newPage) => {
      const clamped = Math.max(1, Math.min(newPage, totalPages));
      setPage(clamped);
    },
    [totalPages]
  );

  // Reset to page 1 when total changes enough to make current page invalid
  useMemo(() => {
    if (page > totalPages) {
      setPage(1);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [totalPages]);

  const skip = (page - 1) * pageSize;
  const limit = pageSize;

  return { page, totalPages, handlePageChange, skip, limit };
}

export default usePagination;
