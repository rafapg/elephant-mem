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
 *     exchange/raw-<id>.jsonl     out: a header line, then one line per message
 *     batches/                    the cleaner's, swept here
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

#define KEEP_SECONDS (48 * 3600)
#define INPUT_LIMIT (4 * 1024 * 1024)

static char root[PATH_MAX], dbpath[PATH_MAX], request_id[33];
static int open_timeout = 20;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int opened; /* guarded by lock: the first open() came back */

static void path_in(char *out, const char *rel) {
    if (snprintf(out, PATH_MAX, "%s/%s", root, rel) >= PATH_MAX) exit(3);
}

/* A new private file, never one that was already there and never a link. */
static FILE *create_private(const char *path) {
    unlink(path);
    int fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    return fd < 0 ? NULL : fdopen(fd, "w");
}

static void names(char *tmp, char *final) {
    char rel[64];
    snprintf(rel, sizeof rel, "exchange/raw-%s.tmp", request_id);
    path_in(tmp, rel);
    snprintf(rel, sizeof rel, "exchange/raw-%s.jsonl", request_id);
    path_in(final, rel);
}

/* `state` and `detail` are fixed words of this file, never data. */
static void answer_state(const char *state, const char *detail) {
    char tmp[PATH_MAX], final[PATH_MAX];
    names(tmp, final);
    FILE *f = create_private(tmp);
    if (!f) return;
    fprintf(f, "{\"state\":\"%s\",\"detail\":\"%s\"}\n", state, detail);
    if (fclose(f) == 0) rename(tmp, final);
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

static char *slurp(const char *path) {
    int fd = open(path, O_RDONLY | O_NOFOLLOW);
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

/* Batches nobody finished with do not outlive 48 hours. */
static void sweep(const char *rel) {
    char dir[PATH_MAX], path[PATH_MAX];
    path_in(dir, rel);
    DIR *d = opendir(dir);
    if (!d) return;
    struct dirent *e;
    struct stat st;
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        if (snprintf(path, sizeof path, "%s/%s", dir, e->d_name) >= (int)sizeof path) continue;
        if (lstat(path, &st) == 0 && S_ISREG(st.st_mode) && time(NULL) - st.st_mtime > KEEP_SECONDS)
            unlink(path);
    }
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
 * when the newest messages are deleted. */
static const char *CHECKS =
    "SELECT json_valid(:req) AND json_extract(:req,'$.kind') IN ('messages','list'),"
    " CASE WHEN json_valid(:list) THEN coalesce(json_type(:list,'$.chats'),'')='array' ELSE 0 END,"
    " (json_extract(:req,'$.after.db') IS NOT NULL AND"
    "  (json_extract(:req,'$.after.db') <> (SELECT Z_UUID FROM Z_METADATA LIMIT 1) OR"
    "   json_extract(:req,'$.after.pk') > max("
    "     coalesce((SELECT Z_MAX FROM Z_PRIMARYKEY WHERE upper('Z'||Z_NAME)='ZWAMESSAGE'),0),"
    "     coalesce((SELECT max(Z_PK) FROM ZWAMESSAGE),0)))),"
    " json_extract(:req,'$.kind')";

/* Names and counts only: what the owner needs to choose, no message text. */
static const char *LIST =
    "SELECT json_object('id',s.ZCONTACTJID,'name',s.ZPARTNERNAME,"
    " 'group',s.ZCONTACTJID LIKE '%@g.us',"
    " 'messages_30d',(SELECT count(*) FROM ZWAMESSAGE m WHERE m.ZCHATSESSION=s.Z_PK"
    "   AND m.ZMESSAGEDATE+978307200 > :now-30*86400),"
    " 'mine_30d',(SELECT count(*) FROM ZWAMESSAGE m WHERE m.ZCHATSESSION=s.Z_PK AND m.ZISFROMME=1"
    "   AND m.ZMESSAGETYPE NOT IN (6,10,14) AND m.ZMESSAGEDATE+978307200 > :now-30*86400),"
    " 'replied',EXISTS(SELECT 1 FROM ZWAMESSAGE m WHERE m.ZCHATSESSION=s.Z_PK AND m.ZISFROMME=1"
    "   AND m.ZMESSAGETYPE NOT IN (6,10,14)))"
    " FROM ZWACHATSESSION s WHERE s.ZCONTACTJID LIKE '%@g.us'"
    " OR s.ZCONTACTJID LIKE '%@s.whatsapp.net' OR s.ZCONTACTJID LIKE '%@lid'";

/* The chosen conversations. With `chats` in the request (a proof) the choice is
 * that closed list; without it, the owner's list: a group enters only when
 * marked in, a direct conversation enters once the owner wrote in it, unless
 * taken out. Status, channels and broadcast lists match neither suffix. */
#define CHOSEN \
    "WITH listed(id,chosen) AS (SELECT json_extract(value,'$.id'),json_extract(value,'$.in')" \
    "  FROM json_each(:list,'$.chats'))," \
    " chats(pk,jid,name,grp) AS (SELECT s.Z_PK,s.ZCONTACTJID,s.ZPARTNERNAME,s.ZCONTACTJID LIKE '%@g.us'" \
    "  FROM ZWACHATSESSION s LEFT JOIN listed l ON l.id=s.ZCONTACTJID" \
    "  WHERE (s.ZCONTACTJID LIKE '%@g.us' OR s.ZCONTACTJID LIKE '%@s.whatsapp.net'" \
    "         OR s.ZCONTACTJID LIKE '%@lid')" \
    "  AND CASE WHEN json_type(:req,'$.chats')='array'" \
    "    THEN s.ZCONTACTJID IN (SELECT value FROM json_each(:req,'$.chats'))" \
    "    WHEN s.ZCONTACTJID LIKE '%@g.us' THEN coalesce(l.chosen,0)=1" \
    "    ELSE coalesce(l.chosen,1)=1 AND EXISTS(SELECT 1 FROM ZWAMESSAGE r WHERE r.ZCHATSESSION=s.Z_PK" \
    "      AND r.ZISFROMME=1 AND r.ZMESSAGETYPE NOT IN (6,10,14)) END)," \
    " bounds(low,high) AS (SELECT coalesce(json_extract(:req,'$.after.pk')," \
    "    CASE WHEN json_extract(:req,'$.since') IS NOT NULL THEN 0" \
    "      ELSE (SELECT coalesce(max(Z_PK),0) FROM ZWAMESSAGE) END)," \
    /* The cursor stops right before the first message still open to edits. */ \
    "   coalesce((SELECT min(Z_PK)-1 FROM ZWAMESSAGE WHERE Z_PK > coalesce(json_extract(:req,'$.after.pk'),0)" \
    "      AND ZMESSAGEDATE+978307200 > :now-1200 AND ZMESSAGEDATE+978307200 < :now+86400)," \
    "    (SELECT coalesce(max(Z_PK),0) FROM ZWAMESSAGE)))," \
    " picked(pk) AS (SELECT m.Z_PK FROM ZWAMESSAGE m, bounds b WHERE m.Z_PK > b.low AND m.Z_PK <= b.high" \
    "   AND m.ZCHATSESSION IN (SELECT pk FROM chats)" \
    "   AND (json_extract(:req,'$.since') IS NULL OR m.ZMESSAGEDATE+978307200 >= json_extract(:req,'$.since'))" \
    "   AND (json_extract(:req,'$.until') IS NULL OR m.ZMESSAGEDATE+978307200 < json_extract(:req,'$.until'))" \
    "   ORDER BY m.Z_PK LIMIT :limit+1)," \
    " page(pk) AS (SELECT pk FROM picked ORDER BY pk LIMIT :limit)"

static const char *HEADER =
    CHOSEN
    " SELECT json_object('state',CASE WHEN EXISTS(SELECT 1 FROM page) THEN 'ok' ELSE 'empty' END,"
    " 'db',(SELECT Z_UUID FROM Z_METADATA LIMIT 1),"
    " 'pk',CASE WHEN (SELECT count(*) FROM picked) > :limit THEN (SELECT max(pk) FROM page)"
    "   ELSE max((SELECT high FROM bounds),coalesce(json_extract(:req,'$.after.pk'),0)) END,"
    " 'more',json(CASE WHEN (SELECT count(*) FROM picked) > :limit THEN 'true' ELSE 'false' END))";

/* The page, then up to 10 earlier messages of each conversation in it. A direct
 * conversation whose first message by the owner is new to the cursor just
 * entered: its earlier messages were never read, so they come as content. */
static const char *MESSAGES =
    CHOSEN ","
    " firsts(chat,pk) AS (SELECT m.ZCHATSESSION,min(m.Z_PK) FROM page JOIN ZWAMESSAGE m ON m.Z_PK=page.pk"
    "   GROUP BY m.ZCHATSESSION),"
    " entered(chat) AS (SELECT f.chat FROM firsts f JOIN chats c ON c.pk=f.chat WHERE c.grp=0"
    "   AND json_extract(:req,'$.after.pk') IS NOT NULL AND json_type(:req,'$.chats') IS NULL"
    "   AND (SELECT min(r.Z_PK) FROM ZWAMESSAGE r WHERE r.ZCHATSESSION=f.chat AND r.ZISFROMME=1"
    "        AND r.ZMESSAGETYPE NOT IN (6,10,14)) > json_extract(:req,'$.after.pk')),"
    " before(pk,chat,n) AS (SELECT m.Z_PK,f.chat,row_number() OVER (PARTITION BY f.chat ORDER BY m.Z_PK DESC)"
    "   FROM firsts f JOIN ZWAMESSAGE m ON m.ZCHATSESSION=f.chat AND m.Z_PK < f.pk"
    "   WHERE m.ZMESSAGETYPE NOT IN (6,10,14,15)),"
    " wanted(pk,context) AS (SELECT pk,0 FROM page UNION ALL"
    "   SELECT pk,chat NOT IN (SELECT chat FROM entered) FROM before WHERE n<=10)"
    " SELECT json_object('chat',c.jid,'chat_name',c.name,'group',c.grp,'context',w.context,"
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
    if ((i = sqlite3_bind_parameter_index(s, ":now"))) sqlite3_bind_int64(s, i, (sqlite3_int64)time(NULL));
    return s;
}

static void bind_limit(sqlite3_stmt *s, int limit) {
    int i = sqlite3_bind_parameter_index(s, ":limit");
    if (i) sqlite3_bind_int(s, i, limit);
}

/* Every row is one JSON line. Anything but a clean end leaves no answer. */
static void write_rows(FILE *f, sqlite3_stmt *s) {
    int rc;
    while ((rc = sqlite3_step(s)) == SQLITE_ROW) {
        const char *line = (const char *)sqlite3_column_text(s, 0);
        if (!line || fputs(line, f) < 0 || fputc('\n', f) == EOF) exit(4);
    }
    sqlite3_finalize(s);
    if (rc != SQLITE_DONE) exit(4);
}

int main(void) {
    umask(077);
    /* The home of the user, from the system and not from the environment. */
    struct passwd *pw = getpwuid(getuid());
    if (!pw) return 3;
    snprintf(root, sizeof root, "%s/Library/Application Support/elephant-whatsapp", pw->pw_dir);
    snprintf(dbpath, sizeof dbpath,
             "%s/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite", pw->pw_dir);
#ifdef ELEPHANT_WHATSAPP_TEST
    /* Only the build the tests make can be pointed somewhere else. */
    snprintf(root, sizeof root, "%s", getenv("EW_ROOT"));
    snprintf(dbpath, sizeof dbpath, "%s", getenv("EW_DB"));
    open_timeout = 1;
#endif
    sweep("exchange");
    sweep("batches");

    char path[PATH_MAX];
    path_in(path, "exchange/request.json");
    char *req = slurp(path);
    unlink(path);
    if (!req) return 0; /* started on schedule, only to sweep */
    path_in(path, "conversations.json");
    char *list = slurp(path);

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

    char tmp[PATH_MAX], final[PATH_MAX];
    names(tmp, final);
    FILE *f = create_private(tmp);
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
    if (fclose(f) != 0) return 4;
    return rename(tmp, final) == 0 ? 0 : 4;
}
