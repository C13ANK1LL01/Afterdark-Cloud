/* Afterdark Cloud 4.7.2 taskbar extension. Win64 ABI, PIC.
 * Original app already sends WM_SETICON to host/frame/gallery and updates tray.
 * Refresh existing taskbar pin links without changing pin membership, targets,
 * launch arguments, grouping IDs, or any other app's shortcuts.
 *
 * Symbols orig_* are supplied by patch_taskbar.py from the input PE COFF table.
 */
.intel_syntax noprefix
.section .text
.global resolvePinnedPath
.global refreshProgramsAndPins
.global trayAndRestorePins
.global refreshPins

/* Original refreshIconShortcut's linkPath helper expects a known-folder GUID.
 * The extension can instead pass a tagged explicit path. Only our own bounded
 * UTF-16 buffer (even aligned) is tagged. Existing aligned GUIDs are unchanged.
 * original cp(dst, wchar_capacity, src) is bounded and NUL-terminating. */
resolvePinnedPath:
    test cl, 1
    jz orig_linkPath
    and rcx, -2
    mov r8, rcx
    mov rcx, rdx
    mov edx, 2048
    jmp orig_cp

/* iconChanged calls this instead of its second (Start menu) refresh.
 * Original status is returned exactly; missing/unreadable pinned folders are
 * best effort, and never convert a successful icon selection into a failure.
 * iconChanged already owns the calling thread's initialized COM apartment. */
refreshProgramsAndPins:
    push rbx
    push rsi
    sub rsp, 0x28
    mov rsi, rdx
    /* Precommit for the unprobed original function (see below). */
    sub rsp, 0x3000
    or byte ptr [rsp+0x2000], 0
    or byte ptr [rsp+0x1000], 0
    or byte ptr [rsp], 0
    add rsp, 0x3000
    call orig_refreshIconShortcut
    mov ebx, eax
    mov rcx, rsi
    call refreshPins
    mov eax, ebx
    add rsp, 0x28
    pop rsi
    pop rbx
    ret

/* Existing startup call to addTray is preserved; reuse the saved custom icon
 * if one was loaded, including pins that were added after the icon was chosen.
 * Balance the temporary COM initialization.  No work for default/no icon. */
trayAndRestorePins:
    sub rsp, 0x28
    call orig_addTray
    mov [rsp+0x20], rax
    cmp qword ptr [rip+orig_customIcons], 0
    je .startupDone
    xor ecx, ecx
    mov edx, 2
    call orig_CoInitializeEx
    test eax, eax
    js .startupDone
    lea rcx, [rip+orig_iconFile]
    call refreshPins
    call orig_CoUninitialize
.startupDone:
    mov rax, [rsp+0x20]
    add rsp, 0x28
    ret

/* refreshPins(iconResourcePath)
 *
 * Resolve the user's RoamingAppData and enumerate only existing .lnk files in
 * Explorer's legacy TaskBar pin folder. Windows may keep some pin information
 * in its own databases; do not modify those or attempt to force a pin/unpin.
 * The existing app's refreshIconShortcut loads each link as an IShellLinkW,
 * checks its real target is exactly the app's own executable (case insensitive),
 * changes only its icon resource and saves in place, with SHChangeNotify.
 * We reuse that whole validated implementation rather than creating shortcuts.
 */
refreshPins:
    push rbx
    push rbp
    push rsi
    push rdi
    push r12
    push r13
    push r14
    push r15
    sub rsp, 0x1308
    /* PE has a 4 KiB initial stack commit. Probe pages in order and
       precommit space for the existing refreshIconShortcut function
       (its original 0x2048-byte frame has no explicit stack probe). */
    or byte ptr [rsp+0x1000], 0
    or byte ptr [rsp], 0
    sub rsp, 0x3000
    or byte ptr [rsp+0x2000], 0
    or byte ptr [rsp+0x1000], 0
    or byte ptr [rsp], 0
    add rsp, 0x3000
    mov r15, rcx
    test r15, r15
    jz .pinsDone

    /* Dynamically resolve enumeration APIs, so import table stays unchanged. */
    lea rcx, [rip+kernel32]
    call orig_GetModuleHandleW
    test rax, rax
    jz .pinsDone
    mov rbp, rax
    mov rcx, rbp
    lea rdx, [rip+fnFirst]
    call orig_GetProcAddress
    mov r12, rax
    test r12, r12
    jz .pinsDone
    mov rcx, rbp
    lea rdx, [rip+fnNext]
    call orig_GetProcAddress
    mov r13, rax
    test r13, r13
    jz .pinsDone
    mov rcx, rbp
    lea rdx, [rip+fnClose]
    call orig_GetProcAddress
    mov r14, rax
    test r14, r14
    jz .pinsDone

    /* Stack layout: shadow area 0x00-0x1f; folder output 0x20;
       WIN32_FIND_DATAW from 0x40 (cFileName offset 44); path buffer 0x300. */
    mov qword ptr [rsp+0x20], 0
    lea rcx, [rip+roamingGuid]
    xor edx, edx
    xor r8d, r8d
    lea r9, [rsp+0x20]
    call orig_SHGetKnownFolderPath
    mov rsi, [rsp+0x20]
    test rsi, rsi
    jz .pinsDone
    mov ebp, eax
    test ebp, ebp
    js .freeUnusable
    lea rbx, [rsp+0x300]
    mov rcx, rbx
    mov rdx, rsi
    lea r8, [rip+taskbarSuffix]
    call orig_combine
    mov ebp, eax
    mov rcx, rsi
    call orig_CoTaskMemFree
    test ebp, ebp
    jz .pinsDone

    mov rcx, rbx
    call orig_len
    cmp rax, 2042            /* room for wildcard and NUL */
    ja .pinsDone
    mov ebp, 2048
    sub rbp, rax
    lea rdi, [rbx+rax*2]    /* insertion point after trailing backslash */
    mov dword ptr [rdi], 0x002e002a   /* *. */
    mov dword ptr [rdi+4], 0x006e006c /* ln */
    mov dword ptr [rdi+8], 0x0000006b /* k and NUL */
    mov rcx, rbx
    lea rdx, [rsp+0x40]
    call r12
    cmp rax, -1
    je .pinsDone
    mov rsi, rax
.pinLoop:
    /* Skip directories and reparse points. Verify the real long
       filename has an exact .lnk suffix (not just a DOS wildcard alias). */
    test dword ptr [rsp+0x40], 0x410
    jnz .pinNext
    lea rcx, [rsp+0x6c]
    call orig_len
    cmp rax, 4
    jb .pinNext
    lea rcx, [rsp+0x6c]
    lea rcx, [rcx+rax*2-8]
    cmp word ptr [rcx], 0x2e
    jne .pinNext
    mov eax, dword ptr [rcx+2]
    or eax, 0x00200020
    cmp eax, 0x006e006c
    jne .pinNext
    movzx eax, word ptr [rcx+6]
    or eax, 0x20
    cmp eax, 0x6b
    jne .pinNext
    mov rcx, rdi
    mov rdx, rbp
    lea r8, [rsp+0x6c]      /* WIN32_FIND_DATAW.cFileName */
    call orig_cp
    test eax, eax
    jz .pinNext
    mov rcx, rbx
    or rcx, 1                /* explicit pathname marker for resolvePinnedPath */
    mov rdx, r15
    call orig_refreshIconShortcut
.pinNext:
    mov rcx, rsi
    lea rdx, [rsp+0x40]
    call r13
    test eax, eax
    jne .pinLoop
    mov rcx, rsi
    call r14
    jmp .pinsDone
.freeUnusable:
    mov rcx, rsi
    call orig_CoTaskMemFree
.pinsDone:
    add rsp, 0x1308
    pop r15
    pop r14
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbp
    pop rbx
    ret

.balign 8
/* FOLDERID_RoamingAppData = {3EB685DB-65F9-4CF6-A03A-E3EF65729F3D} */
roamingGuid:
    .byte 0xdb,0x85,0xb6,0x3e,0xf9,0x65,0xf6,0x4c,0xa0,0x3a,0xe3,0xef,0x65,0x72,0x9f,0x3d
kernel32: .string16 "kernel32.dll"
fnFirst: .asciz "FindFirstFileW"
fnNext: .asciz "FindNextFileW"
fnClose: .asciz "FindClose"
.balign 2
taskbarSuffix: .string16 "\\Microsoft\\Internet Explorer\\Quick Launch\\User Pinned\\TaskBar\\"
