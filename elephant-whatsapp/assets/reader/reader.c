/* elephant-whatsapp reader: the only program that gets the macOS permission.
 *
 * One job: answer one request with messages of the chosen conversations, or
 * with a state that says why it could not. It takes no arguments, starts no
 * other program, opens no network connection and writes only inside its own
 * folder. launchd starts it, so the permission is its own and never Claude
 * Code's.
 *
 *   ~/Library/Application Support/elephant-whatsapp/
 *     conversations.json          the owner's list
 *     exchange/request.json       in, deleted as soon as it is read
 *     exchange/lock               the id of the request still being waited for
 *     exchange/raw-<id>.jsonl     out: a header line, then one line per message
 *     batches/                    the cleaner's, swept here
 *
 * Another program of the same user can write in that folder, and must not turn
 * this one into a way to reach what macOS keeps from it. So the folders are
 * opened refusing links, everything is done relative to what was opened, and
 * only files with the names used here are ever deleted.
 *
 * JSON in and out goes through SQLite's own functions, so there is no parser
 * here. Rebuilding this file changes its signature and may cost the owner the
 * permission: what can change without it (noise, masks) lives in whatsapp.py.
 *
 * The queries follow what WhatsApp-Chat-Exporter (MIT, KnugiHK and
 * contributors) documents about this schema. No code of it is used.
 */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <pthread.h>
#include <pwd.h>
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define KEEP_BATCH (48 * 3600)
#define KEEP_RAW 3600 /* unmasked text: gone at the first start after an hour */
#define INPUT_LIMIT (4 * 1024 * 1024)

static char root[PATH_MAX], dbpath[PATH_MAX], request_id[33];
static int root_fd = -1, exchange_fd = -1;
static int open_timeout = 20;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static sqlite3_int64 now; /* one moment for the whole answer, like the transaction */
static int opened; /* guarded by lock: the first open() came back */

/* A folder of ours, or -1 when it is missing or a link put in its place. */
static int folder(const char *name) {
    return openat(root_fd, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
}

static char *slurp(int dir, const char *name) {
    int fd = openat(dir, name, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return NULL;
    struct stat st;
    char *buf = NULL;
    if (fstat(fd, &st) == 0 && S_ISREG(st.st_mode) && st.st_size > 0 && st.st_size <= INPUT_LIMIT &&
        (buf = malloc((size_t)st.st_size + 1))) {
        size_t got = 0;
        ssize_t n;
        while (got < (size_t)st.st_size && (n = read(fd, buf + got, (size_t)st.st_size - got)) > 0)
            got += (size_t)n;
        buf[got] = 0;
    }
    close(fd);
    return buf;
}

/* A new private file, never one that was already there and never a link. */
static FILE *create_answer(void) {
    char tmp[64];
    snprintf(tmp, sizeof tmp, "raw-%s.tmp", request_id);
    unlinkat(exchange_fd, tmp, 0);
    int fd = openat(exchange_fd, tmp, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    return fd < 0 ? NULL : fdopen(fd, "w");
}

/* The answer appears whole, and only while somebody still waits for it: one
 * that came late would leave unmasked text with nobody to delete it. */
static int publish(FILE *f) {
    char tmp[64], final[64];
    snprintf(tmp, sizeof tmp, "raw-%s.tmp", request_id);
    snprintf(final, sizeof final, "raw-%s.jsonl", request_id);
    int whole = fclose(f) == 0;
    char *waiting = slurp(exchange_fd, "lock");
    int wanted = waiting && strcmp(waiting, request_id) == 0;
    free(waiting);
    if (whole && wanted && renameat(exchange_fd, tmp, exchange_fd, final) == 0) return 0;
    unlinkat(exchange_fd, tmp, 0);
    return 4;
}

/* `state` and `detail` are fixed words of this file, never data. */
static void answer_state(const char *state, const char *detail) {
    FILE *f = create_answer();
    if (!f) return;
    fprintf(f, "{\"state\":\"%s\",\"detail\":\"%s\"}\n", state, detail);
    publish(f);
}

static void stop(const char *state, const char *detail) {
    answer_state(state, detail);
    exit(0);
}

/* A missing permission can hang the first open() instead of failing it. */
static void *watchdog(void *unused) {
    (void)unused;
    sleep((unsigned)open_timeout);
    pthread_mutex_lock(&lock);
    if (!opened) {
        answer_state("no-permission", "timeout");
        _exit(0);
    }
    pthread_mutex_unlock(&lock);
    return NULL;
}

/* Only the build the tests make can have a clock that jumps at every look. */
static sqlite3_int64 moment(void) {
    sqlite3_int64 t = (sqlite3_int64)time(NULL);
#ifdef ELEPHANT_WHATSAPP_TEST
    static int looks;
    if (getenv("EW_TICK")) t += atoi(getenv("EW_TICK")) * ++looks;
#endif
    return t;
}

/* `name` is `<prefix><lowercase hex><one of the suffixes>`. */
static int named(const char *name, const char *prefix, const char *const *suffixes) {
    size_t n = strlen(prefix);
    if (strncmp(name, prefix, n) != 0) return 0;
    name += n;
    n = strspn(name, "0123456789abcdef");
    if (n < 6 || n > 32) return 0;
    for (; *suffixes; suffixes++)
        if (strcmp(name + n, *suffixes) == 0) return 1;
    return 0;
}

/* Batches nobody finished with do not outlive 48 hours, raw answers one. Takes
 * the folder already opened, and closes it. */
static void sweep(int fd, const char *prefix, const char *const *suffixes, long keep) {
    DIR *d = fd < 0 ? NULL : fdopendir(fd);
    if (!d) return;
    struct dirent *e;
    struct stat st;
    while ((e = readdir(d)))
        if (named(e->d_name, prefix, suffixes) && fstatat(fd, e->d_name, &st, AT_SYMLINK_NOFOLLOW) == 0 &&
            S_ISREG(st.st_mode) && time(NULL) - st.st_mtime > keep)
            unlinkat(fd, e->d_name, 0);
    closedir(d);
}

static const char *SCHEMA =
    "WITH need(t,c) AS (VALUES"
    " ('ZWAMESSAGE','Z_PK'),('ZWAMESSAGE','ZCHATSESSION'),('ZWAMESSAGE','ZGROUPMEMBER'),"
    " ('ZWAMESSAGE','ZISFROMME'),('ZWAMESSAGE','ZMESSAGETYPE'),('ZWAMESSAGE','ZMESSAGEDATE'),"
    " ('ZWAMESSAGE','ZTEXT'),('ZWAMESSAGE','ZSTANZAID'),"
    " ('ZWACHATSESSION','Z_PK'),('ZWACHATSESSION','ZCONTACTJID'),('ZWACHATSESSION','ZPARTNERNAME'),"
    " ('ZWAGROUPMEMBER','Z_PK'),('ZWAGROUPMEMBER','ZMEMBERJID'),"
    " ('ZWAMEDIAITEM','ZMESSAGE'),('ZWAMEDIAITEM','ZTITLE'),"
    " ('ZWAPROFILEPUSHNAME','ZJID'),('ZWAPROFILEPUSHNAME','ZPUSHNAME'),"
    " ('Z_METADATA','Z_UUID'),('Z_PRIMARYKEY','Z_NAME'),('Z_PRIMARYKEY','Z_MAX'))"
    " SELECT count(*) FROM need WHERE NOT EXISTS"
    " (SELECT 1 FROM pragma_table_info(need.t) p WHERE p.name = need.c)";

/* Row counts as: is the request usable, is the list usable, was the database
 * replaced since the cursor was written. Z_MAX only grows, max(Z_PK) shrinks
 * when the newest messages are deleted. A backup put back keeps the database's
 * name and, once it grew past the cursor, only the messages the cursor stood on
 * tell: another one is in their place. */
static const char *CHECKS =
    "SELECT json_valid(:req) AND json_extract(:req,'$.kind') IN ('messages','list'),"
    " CASE WHEN json_valid(:list) THEN coalesce(json_type(:list,'$.chats'),'')='array' ELSE 0 END,"
    " (json_extract(:req,'$.after.db') IS NOT NULL AND"
    "  (json_extract(:req,'$.after.db') <> (SELECT Z_UUID FROM Z_METADATA LIMIT 1) OR"
    "   json_extract(:req,'$.after.pk') > max("
    "     coalesce((SELECT Z_MAX FROM Z_PRIMARYKEY WHERE upper('Z'||Z_NAME)='ZWAMESSAGE'),0),"
    "     coalesce((SELECT max(Z_PK) FROM ZWAMESSAGE),0)) OR"
    "   EXISTS(SELECT 1 FROM json_each(:req,'$.after.last') j JOIN ZWAMESSAGE m"
    "     ON m.Z_PK=json_extract(j.value,'$[0]') WHERE m.ZSTANZAID IS NOT json_extract(j.value,'$[1]')))),"
    " json_extract(:req,'$.kind')";

/* What counts as the owner having written: not a notice, a deleted message, a
 * sticker or a call. */
#define WROTE "ZISFROMME=1 AND ZMESSAGETYPE NOT IN (6,10,14,15,59)"
#define DATABASE "(SELECT Z_UUID FROM Z_METADATA LIMIT 1)"

/* Names and counts only: what the owner needs to choose, no message text. */
static const char *LIST =
    "SELECT json_object('id',s.ZCONTACTJID,'pk',s.Z_PK,'db'," DATABASE ",'name',s.ZPARTNERNAME,"
    " 'group',s.ZCONTACTJID LIKE '%@g.us',"
    " 'messages_30d',(SELECT count(*) FROM ZWAMESSAGE m WHERE m.ZCHATSESSION=s.Z_PK"
    "   AND m.ZMESSAGEDATE+978307200 > :now-30*86400),"
    " 'mine_30d',(SELECT count(*) FROM ZWAMESSAGE m WHERE m.ZCHATSESSION=s.Z_PK"
    "   AND " WROTE " AND m.ZMESSAGEDATE+978307200 > :now-30*86400),"
    " 'replied',EXISTS(SELECT 1 FROM ZWAMESSAGE m WHERE m.ZCHATSESSION=s.Z_PK"
    "   AND " WROTE "))"
    " FROM ZWACHATSESSION s WHERE s.ZCONTACTJID LIKE '%@g.us'"
    " OR s.ZCONTACTJID LIKE '%@s.whatsapp.net' OR s.ZCONTACTJID LIKE '%@lid'";

/* The chosen conversations. With `chats` in the request (a proof) the choice is
 * that closed list; without it, the owner's list: a group enters only when
 * marked in, a direct conversation enters once the owner wrote in it, unless
 * taken out. A reply still waiting its 20 minutes does not count yet, or what it
 * answers would be delivered a reading before it. Status, channels and broadcast
 * lists match neither suffix.
 *
 * An entry of the list finds its conversation by the id, or by the row it had in
 * this database when the owner marked it, in case WhatsApp gave the conversation
 * another id. `key` is the id the owner's list knows it by. `start` is when the
 * owner let it in: what was sent before stays out, except as context and in a
 * proof. By date and not by position, which another database would not share. */
#define CHOSEN \
    "WITH sessions(pk,jid,name,grp) AS (SELECT Z_PK,ZCONTACTJID,ZPARTNERNAME,ZCONTACTJID LIKE '%@g.us'" \
    "  FROM ZWACHATSESSION WHERE ZCONTACTJID LIKE '%@g.us' OR ZCONTACTJID LIKE '%@s.whatsapp.net'" \
    "    OR ZCONTACTJID LIKE '%@lid')," \
    " entries(id,chosen,mark,start,pk) AS (SELECT json_extract(value,'$.id'),json_extract(value,'$.in')," \
    "    json_extract(value,'$.mark'),coalesce(json_extract(value,'$.from'),0)," \
    "    CASE WHEN json_extract(value,'$.db')=" DATABASE " THEN json_extract(value,'$.pk') END" \
    "  FROM json_each(:list,'$.chats'))," \
    " listed(chat,id,chosen,start) AS (SELECT s.pk,e.id,e.chosen,e.start FROM entries e JOIN sessions s ON s.jid=e.id" \
    "  UNION ALL SELECT s.pk,e.id,e.chosen,e.start FROM entries e JOIN sessions s ON s.pk=e.pk" \
    "  WHERE NOT EXISTS(SELECT 1 FROM sessions o WHERE o.jid=e.id)" \
    "    AND NOT EXISTS(SELECT 1 FROM entries o WHERE o.id=s.jid))," \
    " bounds(low,high) AS (SELECT coalesce(json_extract(:req,'$.after.pk')," \
    "    CASE WHEN json_extract(:req,'$.since') IS NOT NULL THEN 0" \
    "      ELSE (SELECT coalesce(max(Z_PK),0) FROM ZWAMESSAGE) END)," \
    /* The cursor stops right before the first message still open to edits. */ \
    "   coalesce((SELECT min(Z_PK)-1 FROM ZWAMESSAGE WHERE Z_PK > coalesce(json_extract(:req,'$.after.pk'),0)" \
    "      AND ZMESSAGEDATE+978307200 > :now-1200 AND ZMESSAGEDATE+978307200 < :now+86400)," \
    "    (SELECT coalesce(max(Z_PK),0) FROM ZWAMESSAGE)))," \
    " chats(pk,jid,name,grp,key,start) AS (SELECT s.pk,s.jid,s.name,s.grp,coalesce(l.id,s.jid)," \
    "    CASE WHEN json_type(:req,'$.chats')='array' THEN 0 ELSE coalesce(l.start,0) END" \
    "  FROM sessions s LEFT JOIN listed l ON l.chat=s.pk" \
    "  WHERE CASE WHEN json_type(:req,'$.chats')='array'" \
    "    THEN s.jid IN (SELECT value FROM json_each(:req,'$.chats'))" \
    "    WHEN s.grp THEN coalesce(l.chosen,0)=1" \
    "    ELSE coalesce(l.chosen,1)=1 AND EXISTS(SELECT 1 FROM ZWAMESSAGE WHERE ZCHATSESSION=s.pk" \
    "      AND " WROTE " AND Z_PK <= (SELECT high FROM bounds)) END)," \
    " picked(pk) AS (SELECT m.Z_PK FROM bounds b, ZWAMESSAGE m JOIN chats c ON c.pk=m.ZCHATSESSION" \
    "   WHERE m.Z_PK > b.low AND m.Z_PK <= b.high" \
    "   AND (c.start=0 OR m.ZMESSAGEDATE+978307200 >= c.start)" \
    "   AND (json_extract(:req,'$.since') IS NULL OR m.ZMESSAGEDATE+978307200 >= json_extract(:req,'$.since'))" \
    "   AND (json_extract(:req,'$.until') IS NULL OR m.ZMESSAGEDATE+978307200 < json_extract(:req,'$.until'))" \
    "   ORDER BY m.Z_PK LIMIT :limit+1)," \
    " page(pk) AS (SELECT pk FROM picked ORDER BY pk LIMIT :limit)"

/* A direct conversation that has no entry of its own is about to enter, and it may
 * be one the owner took out or marked personal, under a new id: the old one is
 * nowhere and the new id is not a phone number, or both are here under the same
 * name. The owner says which. */
static const char *UNMATCHED =
    CHOSEN ","
    " kept(id,name) AS (SELECT e.id,(SELECT s.name FROM listed l JOIN sessions s ON s.pk=l.chat WHERE l.id=e.id)"
    "   FROM entries e WHERE e.id NOT LIKE '%@g.us' AND (e.chosen=0 OR e.mark='personal')),"
    " entering(jid,name) AS (SELECT c.jid,c.name FROM chats c WHERE c.grp=0 AND NOT EXISTS"
    "   (SELECT 1 FROM listed l WHERE l.chat=c.pk))"
    " SELECT json_type(:req,'$.chats') IS NULL AND EXISTS(SELECT 1 FROM kept k JOIN entering n ON"
    "   (n.jid LIKE '%@lid' AND NOT EXISTS(SELECT 1 FROM listed l WHERE l.id=k.id))"
    "   OR (n.name=k.name AND n.name<>'' AND (n.jid LIKE '%@lid' OR k.id LIKE '%@lid')))";

/* `last` and `at` say where the position stands: the ids WhatsApp gave the last
 * three messages before it, which are random and carry nothing, and the newest
 * date so far. They are how a replaced database is noticed and restarted from. */
static const char *HEADER =
    CHOSEN
    ", position(pk) AS (SELECT CASE WHEN (SELECT count(*) FROM picked) > :limit THEN (SELECT max(pk) FROM page)"
    "   ELSE max((SELECT high FROM bounds),coalesce(json_extract(:req,'$.after.pk'),0)) END)"
    " SELECT json_object('state',CASE WHEN EXISTS(SELECT 1 FROM page) THEN 'ok' ELSE 'empty' END,"
    " 'db'," DATABASE ",'pk',(SELECT pk FROM position),"
    " 'last',(SELECT json_group_array(json_array(Z_PK,ZSTANZAID)) FROM (SELECT Z_PK,ZSTANZAID FROM ZWAMESSAGE"
    "    WHERE Z_PK <= (SELECT pk FROM position) ORDER BY Z_PK DESC LIMIT 3)),"
    " 'at',(SELECT CAST(max(ZMESSAGEDATE)+978307200 AS INTEGER) FROM ZWAMESSAGE"
    "    WHERE Z_PK <= (SELECT pk FROM position) AND ZMESSAGEDATE+978307200 <= :now),"
    " 'more',json(CASE WHEN (SELECT count(*) FROM picked) > :limit THEN 'true' ELSE 'false' END))";

/* The page, then up to 10 earlier messages of each conversation in it. A direct
 * conversation whose first message by the owner is new to the cursor just
 * entered: its earlier messages were never read, so they come as content, and
 * with them all of the day before (up to 100), which may be one long question. */
static const char *MESSAGES =
    CHOSEN ","
    " firsts(chat,pk) AS (SELECT m.ZCHATSESSION,min(m.Z_PK) FROM page JOIN ZWAMESSAGE m ON m.Z_PK=page.pk"
    "   GROUP BY m.ZCHATSESSION),"
    " entered(chat) AS (SELECT f.chat FROM firsts f JOIN chats c ON c.pk=f.chat WHERE c.grp=0"
    "   AND json_extract(:req,'$.after.pk') IS NOT NULL AND json_type(:req,'$.chats') IS NULL"
    "   AND (SELECT min(Z_PK) FROM ZWAMESSAGE WHERE ZCHATSESSION=f.chat AND " WROTE ")"
    "     > json_extract(:req,'$.after.pk')),"
    " before(pk,chat,at,n) AS (SELECT m.Z_PK,f.chat,m.ZMESSAGEDATE,row_number() OVER (PARTITION BY f.chat ORDER BY m.Z_PK DESC)"
    "   FROM firsts f JOIN ZWAMESSAGE m ON m.ZCHATSESSION=f.chat AND m.Z_PK < f.pk"
    "   WHERE m.ZMESSAGETYPE NOT IN (6,10,14,15,59)),"
    " wanted(pk,context) AS (SELECT pk,0 FROM page UNION ALL"
    "   SELECT pk,chat NOT IN (SELECT chat FROM entered) FROM before b WHERE n<=10 OR (n<=100"
    "     AND chat IN (SELECT chat FROM entered) AND at > (SELECT m.ZMESSAGEDATE-86400 FROM firsts f"
    "       JOIN ZWAMESSAGE m ON m.Z_PK=f.pk WHERE f.chat=b.chat)))"
    " SELECT json_object('chat',c.key,'chat_name',c.name,'group',c.grp,"
    "  'context',w.context OR (c.start>0 AND coalesce(m.ZMESSAGEDATE,0)+978307200 < c.start),"
    "  'id',m.ZSTANZAID,'pk',m.Z_PK,'at',CAST(coalesce(m.ZMESSAGEDATE,0)+978307200 AS INTEGER),"
    "  'mine',coalesce(m.ZISFROMME,0),'type',m.ZMESSAGETYPE,'text',m.ZTEXT,"
    "  'title',(SELECT i.ZTITLE FROM ZWAMEDIAITEM i WHERE i.ZMESSAGE=m.Z_PK LIMIT 1),"
    "  'sender',g.ZMEMBERJID,"
    "  'sender_name',(SELECT o.ZPARTNERNAME FROM ZWACHATSESSION o WHERE o.ZCONTACTJID=g.ZMEMBERJID LIMIT 1),"
    "  'sender_push',(SELECT p.ZPUSHNAME FROM ZWAPROFILEPUSHNAME p"
    "     WHERE p.ZJID=CASE WHEN c.grp THEN g.ZMEMBERJID ELSE c.jid END LIMIT 1))"
    " FROM wanted w JOIN ZWAMESSAGE m ON m.Z_PK=w.pk JOIN chats c ON c.pk=m.ZCHATSESSION"
    " LEFT JOIN ZWAGROUPMEMBER g ON g.Z_PK=m.ZGROUPMEMBER ORDER BY m.Z_PK";

static sqlite3 *db;

static sqlite3_stmt *prepare(const char *sql, const char *req, const char *list) {
    sqlite3_stmt *s;
    if (sqlite3_prepare_v2(db, sql, -1, &s, NULL) != SQLITE_OK) stop("schema-changed", "query");
    int i;
    if ((i = sqlite3_bind_parameter_index(s, ":req"))) sqlite3_bind_text(s, i, req, -1, SQLITE_STATIC);
    if ((i = sqlite3_bind_parameter_index(s, ":list"))) sqlite3_bind_text(s, i, list, -1, SQLITE_STATIC);
    if ((i = sqlite3_bind_parameter_index(s, ":now"))) sqlite3_bind_int64(s, i, now);
    return s;
}

static void bind_limit(sqlite3_stmt *s, int limit) {
    int i = sqlite3_bind_parameter_index(s, ":limit");
    if (i) sqlite3_bind_int(s, i, limit);
}

/* Half an answer is no answer: nothing of it stays. */
static void give_up(void) {
    char tmp[64];
    snprintf(tmp, sizeof tmp, "raw-%s.tmp", request_id);
    unlinkat(exchange_fd, tmp, 0);
    exit(4);
}

/* Every row is one JSON line. Anything but a clean end leaves no answer. */
static void write_rows(FILE *f, sqlite3_stmt *s) {
    int rc;
    while ((rc = sqlite3_step(s)) == SQLITE_ROW) {
        const char *line = (const char *)sqlite3_column_text(s, 0);
        if (!line || fputs(line, f) < 0 || fputc('\n', f) == EOF) give_up();
    }
    sqlite3_finalize(s);
    if (rc != SQLITE_DONE) give_up();
}

int main(void) {
    umask(077);
    /* The home of the user, from the system and not from the environment. */
    struct passwd *pw = getpwuid(getuid());
    if (!pw) return 3;
    char home[PATH_MAX];
    if (!realpath(pw->pw_dir, home)) return 3;
    if (snprintf(root, sizeof root, "%s/Library/Application Support/elephant-whatsapp", home) >= (int)sizeof root) return 3;
    snprintf(dbpath, sizeof dbpath,
             "%s/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite", pw->pw_dir);
#ifdef ELEPHANT_WHATSAPP_TEST
    /* Only the build the tests make can be pointed somewhere else. */
    snprintf(root, sizeof root, "%s", getenv("EW_ROOT"));
    snprintf(dbpath, sizeof dbpath, "%s", getenv("EW_DB"));
    open_timeout = 1;
#endif
    if ((root_fd = open(root, O_RDONLY | O_DIRECTORY | O_NOFOLLOW_ANY | O_CLOEXEC)) < 0) return 3;
    sweep(folder("batches"), "", (const char *const[]){".md", ".json", ".md.tmp", ".json.tmp", NULL}, KEEP_BATCH);
    sweep(folder("exchange"), "raw-", (const char *const[]){".jsonl", ".tmp", ".jsonl.tmp", NULL}, KEEP_RAW);

    if ((exchange_fd = folder("exchange")) < 0) return 3;
    char *req = slurp(exchange_fd, "request.json");
    unlinkat(exchange_fd, "request.json", 0);
    if (!req) return 0; /* started on schedule, only to sweep */
    char *list = slurp(root_fd, "conversations.json");

    /* The request's id names the answer, so it is read before the database. */
    sqlite3 *mem;
    sqlite3_stmt *s;
    int limit = 400;
    if (sqlite3_open(":memory:", &mem) != SQLITE_OK) return 3;
    if (sqlite3_prepare_v2(mem, "SELECT json_extract(?1,'$.id'),json_extract(?1,'$.limit') WHERE json_valid(?1)",
                           -1, &s, NULL) != SQLITE_OK) return 3;
    sqlite3_bind_text(s, 1, req, -1, SQLITE_STATIC);
    if (sqlite3_step(s) != SQLITE_ROW) return 3;
    const char *id = (const char *)sqlite3_column_text(s, 0);
    size_t len = id ? strlen(id) : 0;
    if (len < 8 || len > 32 || strspn(id, "0123456789abcdef") != len) return 3;
    memcpy(request_id, id, len + 1);
    if (sqlite3_column_int(s, 1) > 0 && sqlite3_column_int(s, 1) < 5000) limit = sqlite3_column_int(s, 1);
    sqlite3_finalize(s);
    sqlite3_close(mem);

    pthread_t t;
    if (pthread_create(&t, NULL, watchdog, NULL) != 0) return 3;
    int fd = open(dbpath, O_RDONLY), err = errno;
    pthread_mutex_lock(&lock);
    opened = 1;
    pthread_mutex_unlock(&lock);
    if (fd < 0) stop(err == ENOENT ? "schema-changed" : "no-permission", err == ENOENT ? "no-database" : "denied");
    close(fd);

    if (sqlite3_open_v2(dbpath, &db, SQLITE_OPEN_READONLY, NULL) != SQLITE_OK) stop("no-permission", "open");
    sqlite3_busy_timeout(db, 5000);
    /* One read transaction: WhatsApp keeps writing, this sees one moment. */
    int rc = sqlite3_exec(db, "BEGIN; SELECT count(*) FROM sqlite_schema", NULL, NULL, NULL);
    if (rc == SQLITE_NOTADB) stop("schema-changed", "not-a-database");
    if (rc == SQLITE_CANTOPEN || rc == SQLITE_PERM || rc == SQLITE_AUTH) stop("no-permission", "open");
    if (rc != SQLITE_OK) return 4;

    now = moment();
    s = prepare(SCHEMA, req, list);
    if (sqlite3_step(s) != SQLITE_ROW || sqlite3_column_int(s, 0) != 0) stop("schema-changed", "columns");
    sqlite3_finalize(s);

    s = prepare(CHECKS, req, list ? list : "");
    if (sqlite3_step(s) != SQLITE_ROW || !sqlite3_column_int(s, 0)) return 3;
    int listed = sqlite3_column_int(s, 1), replaced = sqlite3_column_int(s, 2);
    int listing = strcmp((const char *)sqlite3_column_text(s, 3), "list") == 0;
    sqlite3_finalize(s);
    if (!listing && !listed) stop("no-list", "conversations");
    if (!listing && replaced) stop("database-replaced", "cursor");

    if (!listing) {
        s = prepare(UNMATCHED, req, list);
        if (sqlite3_step(s) != SQLITE_ROW) return 4;
        int unmatched = sqlite3_column_int(s, 0);
        sqlite3_finalize(s);
        if (unmatched) stop("no-list", "unmatched");
    }

    FILE *f = create_answer();
    if (!f) return 3;
    if (listing) {
        fputs("{\"state\":\"ok\"}\n", f);
        write_rows(f, prepare(LIST, req, list));
    } else {
        s = prepare(HEADER, req, list);
        bind_limit(s, limit);
        write_rows(f, s);
        s = prepare(MESSAGES, req, list);
        bind_limit(s, limit);
        write_rows(f, s);
    }
    sqlite3_exec(db, "COMMIT", NULL, NULL, NULL);
    sqlite3_close(db);
    return publish(f);
}
