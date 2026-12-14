import { readFile, unlink, writeFile } from "node:fs/promises";
function isErrno(error, code) {
    return typeof error === "object" && error !== null && error.code === code;
}
/**
 * Local single-owner PID lockfile guard.
 * Removes stale locks when the recorded PID is no longer running (ESRCH).
 */
export async function acquireLock(lockPath) {
    const release = async () => {
        try {
            await unlink(lockPath);
        }
        catch (error) {
            if (!isErrno(error, "ENOENT"))
                throw error;
        }
    };
    try {
        await writeFile(lockPath, String(process.pid), { flag: "wx" });
    }
    catch (error) {
        if (!isErrno(error, "EEXIST"))
            throw error;
        const pid = Number(await readFile(lockPath, "utf8"));
        if (!Number.isSafeInteger(pid) || pid <= 0) {
            throw new Error(`Invalid lock file: inspect ${lockPath}`);
        }
        try {
            process.kill(pid, 0);
        }
        catch (probeError) {
            if (!isErrno(probeError, "ESRCH"))
                throw probeError;
            await unlink(lockPath);
            await writeFile(lockPath, String(process.pid), { flag: "wx" });
            console.log(`Removed stale lock from process ${pid}.`);
            return release;
        }
        throw new Error(`Process ${pid} owns this data directory; stop it first.`);
    }
    return release;
}
//# sourceMappingURL=lock.js.map