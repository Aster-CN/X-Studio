/*
 * xseed: a deliberately small, standalone native X compiler seed.
 *
 * This is NOT the mature xlang compiler and does not run Python, GCC, an
 * assembler or a linker.  It parses a small subset of X source, directly
 * writes Win64 machine code and emits a PE32+ image.  The implemented
 * bootstrap slice remains intentionally narrow: integer variables, checked
 * arithmetic, if/elif/else/ifs, while, comparisons, and printif of an
 * integer expression or a direct string literal.
 *
 * No libc is required by generated programs.  Only Windows kernel32 imports
 * are used by emitted executables.  The compiler itself is a build-time
 * bootstrap written in C; it is not evidence of self-hosting or of complete
 * X/C/Python compatibility.
 */
#include <ctype.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_VARS 256
#define MAX_LABELS 64
#define MAX_FIXES 65536
#define MAX_SCRATCH 128
#define X_INT_MAX 4294967296LL

typedef struct {
    unsigned char *p;
    size_t n, cap;
} Buf;

static void oom(void) {
    fputs("xseed: out of memory\n", stderr);
    exit(2);
}

static void reserve(Buf *b, size_t extra) {
    if (extra > SIZE_MAX - b->n) oom();
    if (b->n + extra <= b->cap) return;
    size_t cap = b->cap ? b->cap : 256;
    while (cap < b->n + extra) {
        if (cap > SIZE_MAX / 2) oom();
        cap *= 2;
    }
    void *p = realloc(b->p, cap);
    if (!p) oom();
    b->p = p;
    b->cap = cap;
}

static void put(Buf *b, const void *p, size_t n) {
    reserve(b, n + 1);
    if (n) memcpy(b->p + b->n, p, n);
    b->n += n;
    b->p[b->n] = 0;
}

static void put8b(Buf *b, unsigned v) {
    unsigned char c = (unsigned char)v;
    put(b, &c, 1);
}

static void put32b(Buf *b, uint32_t v) {
    unsigned char q[4] = {(unsigned char)v, (unsigned char)(v >> 8),
                          (unsigned char)(v >> 16), (unsigned char)(v >> 24)};
    put(b, q, 4);
}

static void put64b(Buf *b, uint64_t v) {
    put32b(b, (uint32_t)v);
    put32b(b, (uint32_t)(v >> 32));
}

static void wr16(unsigned char *p, unsigned v) {
    p[0] = (unsigned char)v;
    p[1] = (unsigned char)(v >> 8);
}

static void wr32(unsigned char *p, uint32_t v) {
    p[0] = (unsigned char)v;
    p[1] = (unsigned char)(v >> 8);
    p[2] = (unsigned char)(v >> 16);
    p[3] = (unsigned char)(v >> 24);
}

/* ------------------------------------------------------------------ */
/* Lexer                                                               */
/* ------------------------------------------------------------------ */

typedef enum {
    T_EOF, T_NEWLINE, T_IDENT, T_INT, T_STRING,
    T_LPAREN, T_RPAREN, T_PLUS, T_MINUS, T_STAR, T_SLASH, T_PERCENT, T_EQ,
    T_COLON, T_LT, T_GT, T_LE, T_GE, T_EQEQ, T_NE, T_INDENT, T_DEDENT
} Kind;

typedef struct {
    Kind kind;
    char *text;
    size_t len;
    long long value;
    int line;
} Token;

typedef struct {
    Token *v;
    size_t n, cap;
} Tokens;

static void tokens_push(Tokens *t, Token tok) {
    if (t->n == t->cap) {
        size_t nc = t->cap ? t->cap * 2 : 128;
        void *p = realloc(t->v, nc * sizeof(*t->v));
        if (!p) oom();
        t->v = p;
        t->cap = nc;
    }
    t->v[t->n++] = tok;
}

static int err_line = 1;

static void syntax(const char *msg) {
    fprintf(stderr, "xseed: line %d: %s\n", err_line, msg);
    exit(1);
}

static void lex_source(const char *src, size_t n, Tokens *out) {
    size_t i = 0;
    int line = 1, bol = 1;
    int levels[64] = {0}, nlevels = 1;
    while (i < n) {
        unsigned char c = (unsigned char)src[i];
        if (c == '\r') { i++; continue; }
        if (c == '\n') {
            if (!bol) tokens_push(out, (Token){.kind = T_NEWLINE, .line = line});
            i++;
            line++;
            bol = 1;
            continue;
        }
        if (bol) {
            size_t j = i;
            int indent = 0;
            while (j < n && (src[j] == ' ' || src[j] == '\t')) {
                if (src[j] == '\t') indent = (indent + 4) / 4 * 4;
                else indent++;
                j++;
            }
            if (j >= n) { i = j; break; }
            if (src[j] == '\n' || src[j] == '\r') { i = j; continue; }
            if (src[j] == '#') {
                size_t e = j;
                while (e < n && src[e] != '\n' && src[e] != '\r') e++;
                if (j + 1 < e && src[j + 1] == '#') {
                    i = e;
                    continue; /* X 0.1.1+ line comment */
                }
                if (j + 8 <= e && !strncmp(src + j, "#xiflook", 8)) {
                    i = e;
                    continue; /* accepted headed-mode marker; no library loading */
                }
                err_line = line;
                syntax("unsupported preprocessor/header line in xseed");
            }
            if (indent > levels[nlevels - 1]) {
                if (nlevels >= 64) syntax("too many indentation levels");
                levels[nlevels++] = indent;
                tokens_push(out, (Token){.kind = T_INDENT, .line = line});
            } else if (indent < levels[nlevels - 1]) {
                while (nlevels > 1 && levels[nlevels - 1] > indent) {
                    nlevels--;
                    tokens_push(out, (Token){.kind = T_DEDENT, .line = line});
                }
                if (levels[nlevels - 1] != indent) {
                    err_line = line;
                    syntax("unindent does not match any outer indentation level");
                }
            }
            i = j;
            bol = 0;
            continue;
        }
        if (c == ' ' || c == '\t' || c == '\f' || c == '\v') {
            i++;
            continue;
        }
        if (isalpha(c) || c == '_') {
            size_t s = i++;
            while (i < n && (isalnum((unsigned char)src[i]) || src[i] == '_')) i++;
            char *name = malloc(i - s + 1);
            if (!name) oom();
            memcpy(name, src + s, i - s);
            name[i - s] = 0;
            tokens_push(out, (Token){.kind = T_IDENT, .text = name, .len = i - s, .line = line});
            continue;
        }
        if (isdigit(c)) {
            size_t s = i;
            while (i < n && isdigit((unsigned char)src[i])) i++;
            char *tmp = malloc(i - s + 1);
            if (!tmp) oom();
            memcpy(tmp, src + s, i - s);
            tmp[i - s] = 0;
            errno = 0;
            char *end = NULL;
            unsigned long long v = strtoull(tmp, &end, 10);
            err_line = line;
            if (errno || !end || *end || v > (unsigned long long)X_INT_MAX * 2) {
                free(tmp);
                syntax("integer literal outside supported bootstrap range");
            }
            free(tmp);
            tokens_push(out, (Token){.kind = T_INT, .value = (long long)v, .line = line});
            continue;
        }
        if (c == '"') {
            Buf text = {0};
            i++;
            int closed = 0;
            while (i < n) {
                unsigned char d = (unsigned char)src[i++];
                if (d == '"') { closed = 1; break; }
                if (d == '\n' || d == '\r') break;
                if (d == '\\') {
                    if (i >= n) break;
                    unsigned char e = (unsigned char)src[i++];
                    switch (e) {
                        case 'n': put8b(&text, '\n'); break;
                        case 'r': put8b(&text, '\r'); break;
                        case 't': put8b(&text, '\t'); break;
                        case '\\': put8b(&text, '\\'); break;
                        case '"': put8b(&text, '"'); break;
                        case '0': put8b(&text, 0); break;
                        default:
                            err_line = line;
                            syntax("unsupported escape in xseed-0 string literal");
                    }
                } else {
                    put8b(&text, d);
                }
            }
            err_line = line;
            if (!closed) syntax("unterminated string literal");
            tokens_push(out, (Token){.kind = T_STRING, .text = (char *)text.p, .len = text.n, .line = line});
            continue;
        }
        i++;
        Kind k;
        switch (c) {
            case '(': k = T_LPAREN; break;
            case ')': k = T_RPAREN; break;
            case '+': k = T_PLUS; break;
            case '-': k = T_MINUS; break;
            case '*': k = T_STAR; break;
            case '/': k = T_SLASH; break;
            case '%': k = T_PERCENT; break;
            case ':': k = T_COLON; break;
            case '=':
                if (i < n && src[i] == '=') { i++; k = T_EQEQ; }
                else k = T_EQ;
                break;
            case '!':
                if (i < n && src[i] == '=') { i++; k = T_NE; break; }
                err_line = line;
                syntax("unsupported character in xseed source");
                return;
            case '<':
                if (i < n && src[i] == '=') { i++; k = T_LE; }
                else k = T_LT;
                break;
            case '>':
                if (i < n && src[i] == '=') { i++; k = T_GE; }
                else k = T_GT;
                break;
            default:
                err_line = line;
                syntax("unsupported character in xseed source");
        }
        tokens_push(out, (Token){.kind = k, .line = line});
    }
    if (out->n && out->v[out->n - 1].kind != T_NEWLINE)
        tokens_push(out, (Token){.kind = T_NEWLINE, .line = line});
    while (nlevels > 1) {
        nlevels--;
        tokens_push(out, (Token){.kind = T_DEDENT, .line = line});
    }
    tokens_push(out, (Token){.kind = T_EOF, .line = line});
}

/* ------------------------------------------------------------------ */
/* AST and parser                                                      */
/* ------------------------------------------------------------------ */

typedef enum {
    E_INT, E_STR, E_VAR, E_NEG, E_ADD, E_SUB, E_MUL, E_DIV, E_MOD,
    E_BOOL, E_CMPEQ, E_CMPNE, E_CMPLT, E_CMPLE, E_CMPGT, E_CMPGE
} EKind;
typedef struct Expr {
    EKind kind;
    long long value;
    char *text;
    size_t len;
    struct Expr *left, *right;
} Expr;

typedef enum { S_ASSIGN, S_PRINT, S_IF, S_WHILE, S_BLOCK } SKind;
typedef struct Stmt {
    SKind kind;
    char *name;
    Expr *expr;
    struct Stmt *body;
    struct Stmt *otherwise; /* chained elif/ifs clause or final else block */
    struct Stmt *next;
} Stmt;

typedef struct {
    Tokens t;
    size_t at;
    char *vars[MAX_VARS];
    int nvars;
    Stmt *head, *tail;
} Parser;

static Token *peek(Parser *p) { return &p->t.v[p->at]; }
static int accept(Parser *p, Kind k) {
    if (peek(p)->kind == k) { p->at++; return 1; }
    return 0;
}
static void expect(Parser *p, Kind k, const char *msg) {
    if (!accept(p, k)) {
        err_line = peek(p)->line;
        syntax(msg);
    }
}
static int is_kw(const Token *t, const char *s) {
    return t->kind == T_IDENT && t->len == strlen(s) && !memcmp(t->text, s, t->len);
}
static int var_index(Parser *p, const char *name) {
    for (int i = 0; i < p->nvars; i++) if (!strcmp(p->vars[i], name)) return i;
    return -1;
}
static int add_var(Parser *p, const char *name) {
    int i = var_index(p, name);
    if (i >= 0) return i;
    if (p->nvars >= MAX_VARS) syntax("too many variables in xseed-0 slice");
    p->vars[p->nvars] = strdup(name);
    if (!p->vars[p->nvars]) oom();
    return p->nvars++;
}
static Expr *new_expr(EKind k, Expr *l, Expr *r) {
    Expr *e = calloc(1, sizeof(*e));
    if (!e) oom();
    e->kind = k; e->left = l; e->right = r;
    return e;
}

static Expr *parse_expr(Parser *p);

static Expr *parse_primary(Parser *p) {
    Token *t = peek(p);
    if (accept(p, T_LPAREN)) {
        Expr *e = parse_expr(p);
        expect(p, T_RPAREN, "expected ')'");
        return e;
    }
    if (accept(p, T_INT)) {
        if ((unsigned long long)t->value > (unsigned long long)X_INT_MAX) {
            err_line = t->line;
            syntax("integer literal exceeds int range; xseed-0 has no loint");
        }
        Expr *e = new_expr(E_INT, NULL, NULL);
        e->value = t->value;
        return e;
    }
    if (accept(p, T_STRING)) {
        Expr *e = new_expr(E_STR, NULL, NULL);
        e->text = t->text; e->len = t->len;
        return e;
    }
    if (t->kind == T_IDENT) {
        if (is_kw(t, "true") || is_kw(t, "false")) {
            p->at++;
            Expr *e = new_expr(E_BOOL, NULL, NULL);
            e->value = is_kw(t, "true") ? 1 : 0;
            return e;
        }
        if (is_kw(t, "printif")) {
            err_line = t->line;
            syntax("identifier is not an xseed integer value");
        }
        if (var_index(p, t->text) < 0) {
            err_line = t->line;
            fprintf(stderr, "xseed: line %d: unknown integer variable '%s'\n", t->line, t->text);
            exit(1);
        }
        p->at++;
        Expr *e = new_expr(E_VAR, NULL, NULL);
        e->text = t->text;
        return e;
    }
    err_line = t->line;
    syntax("expected integer expression");
    return NULL;
}

static Expr *parse_unary(Parser *p) {
    if (accept(p, T_PLUS)) return parse_unary(p);
    if (accept(p, T_MINUS)) return new_expr(E_NEG, parse_unary(p), NULL);
    return parse_primary(p);
}

static Expr *parse_mul(Parser *p) {
    Expr *e = parse_unary(p);
    for (;;) {
        EKind k;
        if (accept(p, T_STAR)) k = E_MUL;
        else if (accept(p, T_SLASH)) k = E_DIV;
        else if (accept(p, T_PERCENT)) k = E_MOD;
        else return e;
        e = new_expr(k, e, parse_unary(p));
    }
}

static Expr *parse_add(Parser *p) {
    Expr *e = parse_mul(p);
    for (;;) {
        EKind k;
        if (accept(p, T_PLUS)) k = E_ADD;
        else if (accept(p, T_MINUS)) k = E_SUB;
        else return e;
        e = new_expr(k, e, parse_mul(p));
    }
}

static Expr *parse_expr(Parser *p) {
    /* NUL bytes can occur inside a string literal's decoded token. */
    return parse_add(p);
}

static Expr *parse_condition(Parser *p) {
    Expr *left = parse_expr(p);
    Kind k = peek(p)->kind;
    EKind ek;
    switch (k) {
        case T_EQEQ: ek = E_CMPEQ; break;
        case T_NE:   ek = E_CMPNE; break;
        case T_LT:   ek = E_CMPLT; break;
        case T_LE:   ek = E_CMPLE; break;
        case T_GT:   ek = E_CMPGT; break;
        case T_GE:   ek = E_CMPGE; break;
        default: return left;
    }
    if (left->kind == E_BOOL || left->kind == E_STR) {
        err_line = peek(p)->line;
        syntax("xseed conditions compare two integer expressions");
    }
    p->at++;
    Expr *right = parse_expr(p);
    if (right->kind == E_BOOL || right->kind == E_STR) {
        err_line = peek(p)->line;
        syntax("xseed conditions compare two integer expressions");
    }
    return new_expr(ek, left, right);
}

static Stmt *new_stmt(SKind kind) {
    Stmt *s = calloc(1, sizeof(*s));
    if (!s) oom();
    s->kind = kind;
    return s;
}

static void append_stmt(Stmt **head, Stmt **tail, Stmt *s) {
    if (!*head) *head = s; else (*tail)->next = s;
    *tail = s;
}

static Stmt *parse_statement(Parser *p);

static Stmt *parse_list(Parser *p, int indented) {
    if (indented) {
        expect(p, T_NEWLINE, "expected newline after ':'");
        expect(p, T_INDENT, "expected an indented block");
    }
    Stmt *head = NULL, *tail = NULL;
    for (;;) {
        while (accept(p, T_NEWLINE)) {}
        if (indented && peek(p)->kind == T_DEDENT) { p->at++; break; }
        if (peek(p)->kind == T_EOF) {
            if (indented) {
                err_line = peek(p)->line;
                syntax("unterminated indented block");
            }
            break;
        }
        if (peek(p)->kind == T_INDENT) {
            err_line = peek(p)->line;
            syntax("unexpected indentation");
        }
        append_stmt(&head, &tail, parse_statement(p));
    }
    return head;
}

static Stmt *parse_if(Parser *p, int ifs_mode) {
    Stmt *first = NULL, *last = NULL;
    for (;;) {
        Expr *cond = parse_condition(p);
        expect(p, T_COLON, "expected ':' after condition");
        Stmt *s = new_stmt(S_IF);
        s->expr = cond;
        s->body = parse_list(p, 1);
        if (!first) first = s; else last->otherwise = s;
        last = s;
        Token *n = peek(p);
        if (is_kw(n, "elif")) {
            if (ifs_mode) {
                err_line = n->line;
                syntax("elif cannot continue an ifs chain; use if...elif or ifs...ifs");
            }
            p->at++;
            continue;
        }
        if (ifs_mode && is_kw(n, "ifs")) { p->at++; continue; }
        if (is_kw(n, "else")) {
            p->at++;
            expect(p, T_COLON, "expected ':' after else");
            Stmt *b = new_stmt(S_BLOCK);
            b->body = parse_list(p, 1);
            last->otherwise = b;
        }
        break;
    }
    return first;
}

static Stmt *parse_statement(Parser *p) {
    Token *t = peek(p);
    if (t->kind != T_IDENT) {
        err_line = t->line;
        syntax("expected a statement");
    }
    if (is_kw(t, "if") || is_kw(t, "ifs")) {
        int ifs_mode = is_kw(t, "ifs");
        p->at++;
        return parse_if(p, ifs_mode);
    }
    if (is_kw(t, "while")) {
        p->at++;
        Stmt *s = new_stmt(S_WHILE);
        s->expr = parse_condition(p);
        expect(p, T_COLON, "expected ':' after while condition");
        s->body = parse_list(p, 1);
        return s;
    }
    if (is_kw(t, "elif") || is_kw(t, "else")) {
        err_line = t->line;
        syntax("unexpected elif/else without a matching if");
    }
    Stmt *s = new_stmt(S_ASSIGN);
    if (is_kw(t, "printif")) {
        p->at++;
        expect(p, T_LPAREN, "expected '(' after printif");
        Expr *e = parse_expr(p);
        expect(p, T_RPAREN, "expected ')' after printif argument");
        if (e->kind == E_STR && peek(p)->kind == T_PLUS) {
            err_line = peek(p)->line;
            syntax("xseed does not yet implement string concatenation");
        }
        s->kind = S_PRINT;
        s->expr = e;
    } else {
        if (is_kw(t, "true") || is_kw(t, "false")) {
            err_line = t->line;
            syntax("cannot assign to a reserved boolean literal");
        }
        char *name = t->text;
        p->at++;
        expect(p, T_EQ, "expected '=' after assignment target");
        add_var(p, name);
        s->name = name;
        s->expr = parse_expr(p);
        if (s->expr->kind == E_STR) {
            err_line = t->line;
            syntax("xseed variables are integer-only");
        }
        if (s->expr->kind == E_BOOL) {
            err_line = t->line;
            syntax("xseed variables are integer-only; booleans are only conditions");
        }
    }
    if (peek(p)->kind != T_NEWLINE && peek(p)->kind != T_EOF) {
        err_line = peek(p)->line;
        syntax("unexpected token after statement");
    }
    return s;
}

static void parse_program(Parser *p) {
    p->head = parse_list(p, 0);
    p->tail = p->head;
    while (p->tail && p->tail->next) p->tail = p->tail->next;
}

/* ------------------------------------------------------------------ */
/* Tiny Win64 assembler / PE32+ writer                                 */
/* ------------------------------------------------------------------ */

#define RAX 0
#define RCX 1
#define RDX 2
#define RSP 4
#define RBP 5
#define RDI 7
#define R8 8
#define R9 9
#define R11 11

enum {
    L_RT_WRITE, L_RT_INT, L_RT_CHECK, L_RT_ABORT, L_RT_ADD, L_RT_SUB,
    L_RT_MUL, L_RT_NEG, L_RT_DIV, L_RT_MOD,
    L_INT_NONNEG, L_INT_LOOP, L_INT_NO_SIGN,
    L_STATIC_COUNT
};

typedef struct {
    Buf code, rdata;
    size_t labels[MAX_LABELS];
    int nlabels;
    struct { size_t pos; int kind; size_t val; } fixes[MAX_FIXES];
    int nfixes;
    size_t iat[3], dll_name, ilt, iat_base;
    size_t hint[3], str_overflow;
} Gen;

static void label_here(Gen *g, int id) {
    if (id < 0 || id >= MAX_LABELS) syntax("internal label overflow");
    g->labels[id] = g->code.n;
    if (id + 1 > g->nlabels) g->nlabels = id + 1;
}

static int new_label(Gen *g) {
    int id = g->nlabels;
    if (id < L_STATIC_COUNT) id = L_STATIC_COUNT;
    if (id >= MAX_LABELS) syntax("too many control-flow labels in xseed program");
    g->nlabels = id + 1;
    return id;
}

static void fixadd(Gen *g, size_t pos, int kind, size_t val) {
    if (g->nfixes >= MAX_FIXES) syntax("internal fixup overflow");
    g->fixes[g->nfixes].pos = pos;
    g->fixes[g->nfixes].kind = kind;
    g->fixes[g->nfixes].val = val;
    g->nfixes++;
}

static void rex(Gen *g, int w, int r, int x, int b) {
    int v = 0x40 | (w ? 8 : 0) | (r >= 8 ? 4 : 0) | (x >= 8 ? 2 : 0) | (b >= 8 ? 1 : 0);
    if (v != 0x40) put8b(&g->code, (unsigned)v);
}

static void modrm_reg(Gen *g, int reg, int rm) {
    put8b(&g->code, (unsigned)(0xC0 | ((reg & 7) << 3) | (rm & 7)));
}

static void modrm_disp(Gen *g, int reg, int base, int disp) {
    put8b(&g->code, (unsigned)(0x80 | ((reg & 7) << 3) | (base & 7)));
    if ((base & 7) == 4) put8b(&g->code, 0x24);
    put32b(&g->code, (uint32_t)disp);
}

static void e_mov_rr(Gen *g, int dst, int src) {
    rex(g, 1, src, 0, dst); put8b(&g->code, 0x89); modrm_reg(g, src, dst);
}

static void e_mov_ri32(Gen *g, int reg, uint32_t v) {
    rex(g, 0, 0, 0, reg); put8b(&g->code, (unsigned)(0xB8 + (reg & 7))); put32b(&g->code, v);
}

static void e_mov_ri64(Gen *g, int reg, int64_t v) {
    rex(g, 1, 0, 0, reg); put8b(&g->code, (unsigned)(0xB8 + (reg & 7))); put64b(&g->code, (uint64_t)v);
}

static void e_mov_rm(Gen *g, int dst, int base, int disp) {
    rex(g, 1, dst, 0, base); put8b(&g->code, 0x8B); modrm_disp(g, dst, base, disp);
}

static void e_mov_mr(Gen *g, int base, int disp, int src) {
    rex(g, 1, src, 0, base); put8b(&g->code, 0x89); modrm_disp(g, src, base, disp);
}

static void e_mov_mi32(Gen *g, int base, int disp, int32_t v) {
    rex(g, 1, 0, 0, base); put8b(&g->code, 0xC7); modrm_disp(g, 0, base, disp); put32b(&g->code, (uint32_t)v);
}

static void e_lea(Gen *g, int dst, int base, int disp) {
    rex(g, 1, dst, 0, base); put8b(&g->code, 0x8D); modrm_disp(g, dst, base, disp);
}

static void e_lea_label(Gen *g, int dst, size_t roff) {
    rex(g, 1, dst, 0, 0); put8b(&g->code, 0x8D);
    put8b(&g->code, (unsigned)(((dst & 7) << 3) | 5));
    fixadd(g, g->code.n, 1, roff);
    put32b(&g->code, 0);
}

static void e_alu_rr(Gen *g, int opcode, int dst, int src) {
    rex(g, 1, src, 0, dst); put8b(&g->code, opcode); modrm_reg(g, src, dst);
}

static void e_imul_rr(Gen *g, int dst, int src) {
    rex(g, 1, dst, 0, src); put8b(&g->code, 0x0F); put8b(&g->code, 0xAF); modrm_reg(g, dst, src);
}

static void e_group(Gen *g, int ext, int reg) {
    rex(g, 1, 0, 0, reg); put8b(&g->code, 0xF7); modrm_reg(g, ext, reg);
}

static void e_dec(Gen *g, int reg) {
    rex(g, 1, 0, 0, reg); put8b(&g->code, 0xFF); modrm_reg(g, 1, reg);
}

static void e_sub_rsp(Gen *g, uint32_t n) {
    put8b(&g->code, 0x48); put8b(&g->code, 0x81); put8b(&g->code, 0xEC); put32b(&g->code, n);
}

static void e_store_imm8(Gen *g, int base, int disp, unsigned v) {
    rex(g, 0, 0, 0, base); put8b(&g->code, 0xC6);
    modrm_disp(g, 0, base, disp); put8b(&g->code, v);
}

static void e_store_r8(Gen *g, int base, int disp, int src) {
    rex(g, 0, src, 0, base); put8b(&g->code, 0x88);
    modrm_disp(g, src, base, disp);
}

static void e_add_dl_imm(Gen *g, unsigned v) {
    put8b(&g->code, 0x80); put8b(&g->code, 0xC2); put8b(&g->code, v);
}

static void e_cqo(Gen *g) { put8b(&g->code, 0x48); put8b(&g->code, 0x99); }
static void e_ret(Gen *g) { put8b(&g->code, 0xC3); }
static void e_leave(Gen *g) { put8b(&g->code, 0xC9); }

static void e_call_label(Gen *g, int id) {
    put8b(&g->code, 0xE8); fixadd(g, g->code.n, 0, (size_t)id); put32b(&g->code, 0);
}

static void e_jmp_label(Gen *g, int id) {
    put8b(&g->code, 0xE9); fixadd(g, g->code.n, 0, (size_t)id); put32b(&g->code, 0);
}

static void e_jcc_label(Gen *g, int cc, int id) {
    put8b(&g->code, 0x0F); put8b(&g->code, (unsigned)cc);
    fixadd(g, g->code.n, 0, (size_t)id); put32b(&g->code, 0);
}

static void e_call_iat(Gen *g, int idx) {
    put8b(&g->code, 0xFF); put8b(&g->code, 0x15);
    fixadd(g, g->code.n, 1, g->iat[idx]); put32b(&g->code, 0);
}

static void align_buf(Buf *b, size_t a) {
    while (b->n % a) put8b(b, 0);
}

static size_t add_blob(Gen *g, const unsigned char *p, size_t n, int lf) {
    align_buf(&g->rdata, 8);
    size_t at = g->rdata.n;
    if (n) put(&g->rdata, p, n);
    if (lf) put8b(&g->rdata, '\n');
    put8b(&g->rdata, 0);
    return at;
}

static const char *const imports[] = {"ExitProcess", "GetStdHandle", "WriteFile"};

static void build_imports(Gen *g) {
    for (int i = 0; i < 40; i++) put8b(&g->rdata, 0); /* descriptor + terminator */
    g->ilt = g->rdata.n;
    for (int i = 0; i < 32; i++) put8b(&g->rdata, 0);
    g->iat_base = g->rdata.n;
    for (int i = 0; i < 32; i++) put8b(&g->rdata, 0);
    for (int i = 0; i < 3; i++) {
        align_buf(&g->rdata, 2);
        g->hint[i] = g->rdata.n;
        put8b(&g->rdata, 0);
        put8b(&g->rdata, 0);
        put(&g->rdata, imports[i], strlen(imports[i]) + 1);
        g->iat[i] = g->iat_base + (size_t)i * 8;
    }
    align_buf(&g->rdata, 2);
    g->dll_name = g->rdata.n;
    put(&g->rdata, "KERNEL32.dll", sizeof("KERNEL32.dll"));
    const char *overflow = "XNS0: native overflow or division by zero\n";
    g->str_overflow = add_blob(g, (const unsigned char *)overflow, strlen(overflow), 0);
}

/* ------------------------------------------------------------------ */
/* Emitted native runtime                                              */
/* ------------------------------------------------------------------ */

static void emit_runtime(Gen *g) {
    /* rt_write_bytes(rcx=buffer, rdx=length, r8d=STD_OUTPUT/ERROR selector) */
    label_here(g, L_RT_WRITE);
    put8b(&g->code, 0x55);                 /* push rbp */
    e_mov_rr(g, RBP, RSP);
    e_sub_rsp(g, 96);
    e_mov_mr(g, RBP, -16, RCX);
    e_mov_mr(g, RBP, -24, RDX);
    e_mov_mr(g, RBP, -32, R8);
    e_mov_rr(g, RCX, R8);
    e_call_iat(g, 1);                      /* GetStdHandle */
    e_mov_mr(g, RBP, -8, RAX);
    e_mov_rm(g, RCX, RBP, -8);
    e_mov_rm(g, RDX, RBP, -16);
    e_mov_rm(g, R8, RBP, -24);
    e_lea(g, R9, RBP, -40);
    e_mov_mi32(g, RSP, 32, 0);
    e_call_iat(g, 2);                      /* WriteFile */
    e_leave(g);
    e_ret(g);

    /* rt_print_int: signed RAX in int range -> decimal digits plus one LF. */
    label_here(g, L_RT_INT);
    put8b(&g->code, 0x55);
    e_mov_rr(g, RBP, RSP);
    e_sub_rsp(g, 64);
    e_lea(g, RDI, RBP, -16);
    e_store_imm8(g, RDI, 0, '\n');
    e_lea(g, R11, RDI, 1);
    e_mov_ri64(g, R8, 0);
    e_alu_rr(g, 0x85, RAX, RAX);           /* test rax,rax */
    e_jcc_label(g, 0x8D, L_INT_NONNEG);    /* jge */
    e_group(g, 3, RAX);                    /* neg rax */
    e_mov_ri64(g, R8, 1);
    label_here(g, L_INT_NONNEG);
    e_mov_ri64(g, R9, 10);
    label_here(g, L_INT_LOOP);
    e_alu_rr(g, 0x31, RDX, RDX);           /* xor rdx,rdx */
    e_group(g, 6, R9);                     /* div r9 */
    e_add_dl_imm(g, '0');
    e_dec(g, RDI);
    e_store_r8(g, RDI, 0, RDX);
    e_alu_rr(g, 0x85, RAX, RAX);
    e_jcc_label(g, 0x85, L_INT_LOOP);      /* jne */
    e_alu_rr(g, 0x85, R8, R8);
    e_jcc_label(g, 0x84, L_INT_NO_SIGN);   /* jz */
    e_dec(g, RDI);
    e_store_imm8(g, RDI, 0, '-');
    label_here(g, L_INT_NO_SIGN);
    e_mov_rr(g, RDX, R11);
    e_alu_rr(g, 0x29, RDX, RDI);           /* sub rdx,rdi */
    e_mov_rr(g, RCX, RDI);
    e_mov_ri32(g, R8, 0xFFFFFFF5u);
    e_call_label(g, L_RT_WRITE);
    e_leave(g);
    e_ret(g);

    /* rt_check_bounds: inclusive X int range [-2^32, +2^32]. */
    label_here(g, L_RT_CHECK);
    e_mov_ri64(g, RDX, X_INT_MAX);
    e_alu_rr(g, 0x39, RAX, RDX);           /* cmp rax,rdx */
    e_jcc_label(g, 0x8F, L_RT_ABORT);      /* jg */
    e_mov_ri64(g, RDX, -X_INT_MAX);
    e_alu_rr(g, 0x39, RAX, RDX);
    e_jcc_label(g, 0x8C, L_RT_ABORT);      /* jl */
    e_ret(g);

    /* rt_abort: write fixed diagnostic to stderr, exit 4. */
    label_here(g, L_RT_ABORT);
    e_sub_rsp(g, 40);
    e_lea_label(g, RCX, g->str_overflow);
    e_mov_ri32(g, RDX, (uint32_t)strlen("XNS0: native overflow or division by zero\n"));
    e_mov_ri32(g, R8, 0xFFFFFFF4u);
    e_call_label(g, L_RT_WRITE);
    e_mov_ri32(g, RCX, 4);
    e_call_iat(g, 0);
    put8b(&g->code, 0xCC);

    label_here(g, L_RT_ADD);
    e_alu_rr(g, 0x01, RAX, RCX); put8b(&g->code, 0x0F); put8b(&g->code, 0x80); /* placeholder replaced below */
    /* Replace the two placeholder bytes with jno rt_check_bounds. */
    g->code.n -= 2;
    e_jcc_label(g, 0x81, L_RT_CHECK);
    e_jmp_label(g, L_RT_ABORT);

    label_here(g, L_RT_SUB);
    e_alu_rr(g, 0x29, RAX, RCX);
    e_jcc_label(g, 0x81, L_RT_CHECK);
    e_jmp_label(g, L_RT_ABORT);

    label_here(g, L_RT_MUL);
    e_imul_rr(g, RAX, RCX);
    e_jcc_label(g, 0x81, L_RT_CHECK);
    e_jmp_label(g, L_RT_ABORT);

    label_here(g, L_RT_NEG);
    e_group(g, 3, RAX);
    e_jcc_label(g, 0x81, L_RT_CHECK);
    e_jmp_label(g, L_RT_ABORT);

    label_here(g, L_RT_DIV);
    e_alu_rr(g, 0x85, RCX, RCX);
    e_jcc_label(g, 0x84, L_RT_ABORT);      /* divide by zero */
    e_mov_rr(g, R8, RCX);
    e_cqo(g);
    e_group(g, 7, R8);
    e_jmp_label(g, L_RT_CHECK);

    label_here(g, L_RT_MOD);
    e_alu_rr(g, 0x85, RCX, RCX);
    e_jcc_label(g, 0x84, L_RT_ABORT);
    e_mov_rr(g, R8, RCX);
    e_cqo(g);
    e_group(g, 7, R8);
    e_mov_rr(g, RAX, RDX);
    e_jmp_label(g, L_RT_CHECK);
}

/* ------------------------------------------------------------------ */
/* Code generation                                                     */
/* ------------------------------------------------------------------ */

static void codegen_expr(Gen *g, Parser *p, Expr *e, int depth) {
    if (depth >= MAX_SCRATCH) syntax("expression nesting exceeds xseed-0 scratch budget");
    switch (e->kind) {
        case E_INT: e_mov_ri64(g, RAX, e->value); return;
        case E_VAR: {
            int i = var_index(p, e->text);
            if (i < 0) syntax("unknown variable in codegen");
            e_mov_rm(g, RAX, RBP, -24 - i * 8);
            return;
        }
        case E_NEG:
            codegen_expr(g, p, e->left, depth);
            e_call_label(g, L_RT_NEG);
            return;
        case E_ADD: case E_SUB: case E_MUL: case E_DIV: case E_MOD: {
            codegen_expr(g, p, e->left, depth);
            int slot = -24 - p->nvars * 8 - (depth + 1) * 8;
            e_mov_mr(g, RBP, slot, RAX);
            codegen_expr(g, p, e->right, depth + 1);
            e_mov_rr(g, RCX, RAX);
            e_mov_rm(g, RAX, RBP, slot);
            int id = e->kind == E_ADD ? L_RT_ADD : e->kind == E_SUB ? L_RT_SUB :
                     e->kind == E_MUL ? L_RT_MUL : e->kind == E_DIV ? L_RT_DIV : L_RT_MOD;
            e_call_label(g, id);
            return;
        }
        case E_STR:
            syntax("string expression is not supported in this xseed integer position");
            return;
        case E_BOOL: case E_CMPEQ: case E_CMPNE: case E_CMPLT:
        case E_CMPLE: case E_CMPGT: case E_CMPGE:
            syntax("boolean/comparison expression is only allowed as a condition");
            return;
    }
}

static int expr_has_string(Expr *e) {
    if (!e) return 0;
    return e->kind == E_STR || expr_has_string(e->left) || expr_has_string(e->right);
}

static void codegen_cond_false(Gen *g, Parser *p, Expr *e, int false_label, int depth) {
    if (depth >= MAX_SCRATCH) syntax("condition nesting exceeds xseed scratch budget");
    if (e->kind == E_BOOL) {
        if (!e->value) e_jmp_label(g, false_label);
        return;
    }
    int cc;
    switch (e->kind) {
        case E_CMPEQ: cc = 0x85; break; /* jne when == is false */
        case E_CMPNE: cc = 0x84; break; /* je when != is false */
        case E_CMPLT: cc = 0x8D; break; /* jge when < is false */
        case E_CMPLE: cc = 0x8F; break; /* jg when <= is false */
        case E_CMPGT: cc = 0x8E; break; /* jle when > is false */
        case E_CMPGE: cc = 0x8C; break; /* jl when >= is false */
        default: syntax("condition must be an integer comparison or true/false"); return;
    }
    codegen_expr(g, p, e->left, depth);
    int slot = -24 - p->nvars * 8 - (depth + 1) * 8;
    e_mov_mr(g, RBP, slot, RAX);
    codegen_expr(g, p, e->right, depth + 1);
    e_mov_rr(g, RCX, RAX);
    e_mov_rm(g, RAX, RBP, slot);
    e_alu_rr(g, 0x39, RAX, RCX);           /* signed cmp rax,rcx */
    e_jcc_label(g, cc, false_label);
}

static void codegen_stmt(Gen *g, Parser *p, Stmt *s);

static void codegen_stmt_list(Gen *g, Parser *p, Stmt *s) {
    for (; s; s = s->next) codegen_stmt(g, p, s);
}

static void codegen_stmt(Gen *g, Parser *p, Stmt *s) {
    if (s->kind == S_ASSIGN) {
        codegen_expr(g, p, s->expr, 0);
        int i = var_index(p, s->name);
        if (i < 0) syntax("internal variable table error");
        e_mov_mr(g, RBP, -24 - i * 8, RAX);
    } else if (s->kind == S_PRINT) {
        if (s->expr->kind == E_STR) {
            size_t off = add_blob(g, (const unsigned char *)s->expr->text, s->expr->len, 1);
            e_lea_label(g, RCX, off);
            e_mov_ri32(g, RDX, (uint32_t)(s->expr->len + 1));
            e_mov_ri32(g, R8, 0xFFFFFFF5u);
            e_call_label(g, L_RT_WRITE);
        } else {
            if (expr_has_string(s->expr)) syntax("xseed has no string concatenation or string variables");
            codegen_expr(g, p, s->expr, 0);
            e_call_label(g, L_RT_INT);
        }
    } else if (s->kind == S_BLOCK) {
        codegen_stmt_list(g, p, s->body);
    } else if (s->kind == S_IF) {
        int end = new_label(g);
        for (Stmt *c = s; c && c->kind == S_IF; c = c->otherwise) {
            int next = c->otherwise ? new_label(g) : end;
            codegen_cond_false(g, p, c->expr, next, 0);
            codegen_stmt_list(g, p, c->body);
            if (c->otherwise) {
                e_jmp_label(g, end);
                label_here(g, next);
            }
        }
        if (s->kind == S_IF) {
            /* The final otherwise, when it is an else block, is reached by falling through. */
            Stmt *last = s;
            while (last->otherwise && last->otherwise->kind == S_IF) last = last->otherwise;
            if (last->otherwise && last->otherwise->kind == S_BLOCK)
                codegen_stmt_list(g, p, last->otherwise->body);
        }
        label_here(g, end);
    } else if (s->kind == S_WHILE) {
        int start = new_label(g);
        int end = new_label(g);
        label_here(g, start);
        codegen_cond_false(g, p, s->expr, end, 0);
        codegen_stmt_list(g, p, s->body);
        e_jmp_label(g, start);
        label_here(g, end);
    }
}

static void codegen_program(Gen *g, Parser *p) {
    uint32_t frame = (uint32_t)(24 + p->nvars * 8 + MAX_SCRATCH * 8 + 32);
    frame = (frame + 15u) & ~15u;
    put8b(&g->code, 0x55);
    e_mov_rr(g, RBP, RSP);
    e_sub_rsp(g, frame);
    codegen_stmt_list(g, p, p->head);
    e_mov_ri32(g, RCX, 0);
    e_call_iat(g, 0);                       /* ExitProcess(0) */
    put8b(&g->code, 0xCC);
    emit_runtime(g);
}

/* ------------------------------------------------------------------ */
/* PE32+ image writer                                                 */
/* ------------------------------------------------------------------ */

static size_t up(size_t v, size_t a) { return (v + a - 1) / a * a; }

static void wr64(unsigned char *p, uint64_t v) {
    wr32(p, (uint32_t)v);
    wr32(p + 4, (uint32_t)(v >> 32));
}

static void write_pe(const char *path, Gen *g) {
    const unsigned char *code = g->code.p;
    size_t code_n = g->code.n;
    const unsigned char *rdata = g->rdata.p;
    size_t rdata_n = g->rdata.n;
    const size_t FA = 0x200, SA = 0x1000;
    size_t headers_raw = up(4 + 20 + 240 + 40 * 2, FA);
    size_t text_rva = SA;
    size_t rdata_rva = up(text_rva + code_n, SA);
    size_t text_raw = headers_raw;
    size_t rdata_raw = up(text_raw + code_n, FA);
    size_t raw_rdata_size = up(rdata_n, FA);
    size_t image_size = up(rdata_rva + rdata_n, SA);
    size_t file_size = rdata_raw + raw_rdata_size;
    unsigned char *im = calloc(1, file_size);
    if (!im) oom();
    im[0] = 'M'; im[1] = 'Z';
    wr32(im + 0x3C, 0x80);
    memcpy(im + 0x80, "PE\0\0", 4);
    wr16(im + 0x84, 0x8664);               /* IMAGE_FILE_MACHINE_AMD64 */
    wr16(im + 0x86, 2);
    wr16(im + 0x94, 240);                  /* SizeOfOptionalHeader */
    wr16(im + 0x96, 0x0022);               /* EXECUTABLE_IMAGE | LARGE_ADDRESS_AWARE */
    size_t opt = 0x98;
    wr16(im + opt, 0x020B);                /* PE32+ */
    im[opt + 2] = 14;
    wr32(im + opt + 4, (uint32_t)up(code_n, FA));
    wr32(im + opt + 8, (uint32_t)raw_rdata_size);
    wr32(im + opt + 16, (uint32_t)text_rva);
    wr32(im + opt + 20, (uint32_t)text_rva);
    wr64(im + opt + 24, 0x140000000ULL);
    wr32(im + opt + 32, (uint32_t)SA);
    wr32(im + opt + 36, (uint32_t)FA);
    wr16(im + opt + 40, 6); wr16(im + opt + 48, 6);
    wr32(im + opt + 56, (uint32_t)image_size);
    wr32(im + opt + 60, (uint32_t)headers_raw);
    wr16(im + opt + 68, 3);                /* console subsystem */
    wr16(im + opt + 70, 0x8100);
    wr64(im + opt + 72, 0x100000); wr64(im + opt + 80, 0x1000);
    wr64(im + opt + 88, 0x100000); wr64(im + opt + 96, 0x1000);
    wr32(im + opt + 108, 16);
    /* Import directory and IAT directory are patched by the caller through
       known fixed offsets in rdata. */
    uint32_t rd = (uint32_t)rdata_rva;
    wr32(im + opt + 112 + 8, rd); wr32(im + opt + 112 + 12, 40);
    wr32(im + opt + 112 + 12 * 8, rd + g->iat_base); wr32(im + opt + 112 + 12 * 8 + 4, 32);

    size_t sh = opt + 240;
    memcpy(im + sh, ".text", 5);
    wr32(im + sh + 8, (uint32_t)code_n);
    wr32(im + sh + 12, (uint32_t)text_rva);
    wr32(im + sh + 16, (uint32_t)up(code_n, FA));
    wr32(im + sh + 20, (uint32_t)text_raw);
    wr32(im + sh + 36, 0x60000020u);
    memcpy(im + sh + 40, ".rdata", 6);
    wr32(im + sh + 48, (uint32_t)rdata_n);
    wr32(im + sh + 52, (uint32_t)rdata_rva);
    wr32(im + sh + 56, (uint32_t)up(rdata_n, FA));
    wr32(im + sh + 60, (uint32_t)rdata_raw);
    wr32(im + sh + 76, 0xC0000040u);
    memcpy(im + text_raw, code, code_n);
    memcpy(im + rdata_raw, rdata, rdata_n);
    FILE *f = fopen(path, "wb");
    if (!f) {
        fprintf(stderr, "xseed: cannot write %s: %s\n", path, strerror(errno));
        free(im);
        exit(1);
    }
    int ok = fwrite(im, 1, file_size, f) == file_size && fclose(f) == 0;
    free(im);
    if (!ok) {
        fprintf(stderr, "xseed: write failed for %s\n", path);
        exit(1);
    }
}

static void link_image(Gen *g) {
    const size_t TEXT_RVA = 0x1000;
    size_t rdata_rva = up(TEXT_RVA + g->code.n, 0x1000);
    for (int i = 0; i < g->nfixes; i++) {
        size_t pos = g->fixes[i].pos;
        int64_t target = g->fixes[i].kind == 0
            ? (int64_t)(TEXT_RVA + g->labels[g->fixes[i].val])
            : (int64_t)(rdata_rva + g->fixes[i].val);
        int64_t where = (int64_t)(TEXT_RVA + pos + 4);
        int64_t rel = target - where;
        if (rel < INT32_MIN || rel > INT32_MAX) syntax("internal rel32 overflow");
        wr32(g->code.p + pos, (uint32_t)(int32_t)rel);
    }
    /* Complete the deterministic KERNEL32 import layout now that its RVA is known. */
    wr32(g->rdata.p + 0, (uint32_t)(rdata_rva + g->ilt));
    wr32(g->rdata.p + 12, (uint32_t)(rdata_rva + g->dll_name));
    wr32(g->rdata.p + 16, (uint32_t)(rdata_rva + g->iat_base));
    for (int i = 0; i < 3; i++) {
        uint64_t thunk = (uint64_t)rdata_rva + g->hint[i];
        wr64(g->rdata.p + g->ilt + (size_t)i * 8, thunk);
        wr64(g->rdata.p + g->iat_base + (size_t)i * 8, thunk);
    }
}

static char *read_file(const char *path, size_t *out_n) {
    FILE *f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "xseed: cannot read %s: %s\n", path, strerror(errno));
        return NULL;
    }
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return NULL; }
    long n = ftell(f);
    if (n < 0 || n > 8 * 1024 * 1024) { fclose(f); fputs("xseed: source too large\n", stderr); return NULL; }
    rewind(f);
    char *s = malloc((size_t)n + 1);
    if (!s) oom();
    size_t got = fread(s, 1, (size_t)n, f);
    fclose(f);
    if (got != (size_t)n) { free(s); return NULL; }
    s[n] = 0;
    *out_n = (size_t)n;
    return s;
}

static void usage(void) {
    puts("xseed 0.2.0 - standalone native X control-flow slice (C seed, Win64)");
    puts("usage: xseed build <source.x> -o <output.exe>");
    puts("slice: integer variables, arithmetic/comparisons, if/elif/else/ifs, while, printif(int|string literal)");
    puts("not supported: dif/functions, break, floats/loint, string variables, C/Python sources");
}

int main(int argc, char **argv) {
    if (argc == 2 && (!strcmp(argv[1], "--version") || !strcmp(argv[1], "-v"))) {
        puts("xseed 0.2.0"); return 0;
    }
    if (argc != 5 || strcmp(argv[1], "build") || strcmp(argv[3], "-o")) {
        usage(); return 2;
    }
    size_t n = 0;
    char *src = read_file(argv[2], &n);
    if (!src) return 1;
    Parser p = {0};
    lex_source(src, n, &p.t);
    parse_program(&p);
    Gen g = {0};
    build_imports(&g);
    codegen_program(&g, &p);
    link_image(&g);
    write_pe(argv[4], &g);
    printf("xseed: wrote %s (%zu bytes code, %zu bytes rdata, no Python/GCC/assembler invoked)\n",
           argv[4], g.code.n, g.rdata.n);
    return 0;
}
