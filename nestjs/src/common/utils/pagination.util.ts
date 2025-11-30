export interface PaginationOptions {
  skip?: number;
  limit?: number;
  page?: number;
  pageSize?: number;
}

export interface PaginationResult<T> {
  data: T[];
  total: number;
  skip: number;
  limit: number;
  page?: number;
  totalPages?: number;
  hasMore: boolean;
}

export class PaginationUtil {
  static normalize(options: PaginationOptions): { skip: number; limit: number } {
    if (options.page && options.pageSize) {
      return {
        skip: (options.page - 1) * options.pageSize,
        limit: options.pageSize,
      };
    }

    return {
      skip: options.skip || 0,
      limit: options.limit || 10,
    };
  }

  static createResult<T>(
    data: T[],
    total: number,
    options: PaginationOptions,
  ): PaginationResult<T> {
    const { skip, limit } = this.normalize(options);
    const page = options.page || Math.floor(skip / limit) + 1;
    const pageSize = options.pageSize || limit;
    const totalPages = Math.ceil(total / pageSize);

    return {
      data,
      total,
      skip,
      limit: pageSize,
      page,
      totalPages,
      hasMore: skip + pageSize < total,
    };
  }
}

