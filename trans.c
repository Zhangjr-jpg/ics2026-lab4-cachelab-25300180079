/*
 * trans.c - Matrix transpose B = A^T
 *
 * Each transpose function must have a prototype of the form:
 * void trans(int M, int N, int A[N][M], int B[M][N]);
 *
 * A transpose function is evaluated by counting the number of misses
 * on a 1KB direct mapped cache with a block size of 32 bytes.
 */
#include <stdio.h>
#include "cachelab.h"

int is_transpose(int M, int N, int A[N][M], int B[M][N]);

/*
 * transpose_submit - This is the solution transpose function that you
 *     will be graded on for Part B of the assignment. Do not change
 *     the description string "Transpose submission", as the driver
 *     searches for that string to identify the transpose function to
 *     be graded.
 */
char transpose_submit_desc[] = "Transpose submission";
void transpose_submit(int M, int N, int A[N][M], int B[M][N])
{
    if (M == 64 && N == 64) {
        /* 8 行 × 4 列分块：每行先把 4 个元素读入局部变量，再转置写回。
           这样 A 的一整行和 B 的对应 4 列都留在缓存里，减少直接映射冲突。 */
        for (int i = 0; i < N; i += 8) {
            for (int j = 0; j < M; j += 4) {
                for (int r = i; r < i + 8; r++) {
                    int t0 = A[r][j];
                    int t1 = A[r][j + 1];
                    int t2 = A[r][j + 2];
                    int t3 = A[r][j + 3];
                    B[j][r] = t0;
                    B[j + 1][r] = t1;
                    B[j + 2][r] = t2;
                    B[j + 3][r] = t3;
                }
            }
        }
        return;
    }

    /* 其他尺寸用普通分块，边界用 min 判断兼容非整除尺寸 */
    int bs = (M == 32 && N == 32) ? 8 : 16;
    for (int i = 0; i < N; i += bs) {
        int imax = i + bs < N ? i + bs : N;
        for (int j = 0; j < M; j += bs) {
            int jmax = j + bs < M ? j + bs : M;
            for (int ii = i; ii < imax; ii++) {
                for (int jj = j; jj < jmax; jj++) {
                    int tmp = A[ii][jj];
                    B[jj][ii] = tmp;
                }
            }
        }
    }
}

/*
 * You can define additional transpose functions below. We've defined
 * a simple one below to help you get started.
 */

/*
 * trans - A simple baseline transpose function, not optimized for the cache.
 */
char trans_desc[] = "Simple row-wise scan transpose";
void trans(int M, int N, int A[N][M], int B[M][N])
{
    int i, j, tmp;

    for (i = 0; i < N; i++) {
        for (j = 0; j < M; j++) {
            tmp = A[i][j];
            B[j][i] = tmp;
        }
    }

}

/*
 * registerFunctions - This function registers your transpose
 *     functions with the driver.  At runtime, the driver will
 *     evaluate each of the registered functions and summarize their
 *     performance. This is a handy way to experiment with different
 *     transpose strategies.
 */
void registerFunctions()
{
    /* Register your solution function */
    registerTransFunction(transpose_submit, transpose_submit_desc);

    /* Register any additional transpose functions */
    registerTransFunction(trans, trans_desc);

}

/*
 * is_transpose - This helper function checks if B is the transpose of
 *     A. You can check the correctness of your transpose by calling
 *     it before returning from the transpose function.
 */
int is_transpose(int M, int N, int A[N][M], int B[M][N])
{
    int i, j;

    for (i = 0; i < N; i++) {
        for (j = 0; j < M; ++j) {
            if (A[i][j] != B[j][i]) {
                return 0;
            }
        }
    }
    return 1;
}

