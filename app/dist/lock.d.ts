export type ReleaseLock = () => Promise<void>;
/**
 * Local single-owner PID lockfile guard.
 * Removes stale locks when the recorded PID is no longer running (ESRCH).
 */
export declare function acquireLock(lockPath: string): Promise<ReleaseLock>;
