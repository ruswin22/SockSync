import socket, os, sys, ast, struct

HOST = "127.0.0.1"
PORT = 5001

def folder_state(base):
    files = {}
    for root, _, names in os.walk(base):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, base)
            st = os.stat(p)
            files[rel] = (int(st.st_mtime), st.st_size)
    return files

def recv_all(sock, size):
    data = b""
    while len(data) < size:
        data += sock.recv(size - len(data))
    return data

def send_upload(sock, base, rel):
    path = os.path.join(base, rel)
    data = open(path, "rb").read()
    sock.send(struct.pack("!I", 1))
    sock.send(struct.pack("!I", len(rel)))
    sock.send(rel.encode())
    sock.send(struct.pack("!Q", len(data)))
    sock.sendall(data)

def send_delete(sock, rel):
    sock.send(struct.pack("!I", 2))
    sock.send(struct.pack("!I", len(rel)))
    sock.send(rel.encode())

def main():
    local = sys.argv[1]

    sock = socket.socket()
    sock.connect((HOST, PORT))

    size = struct.unpack("!I", sock.recv(4))[0]
    remote_state = ast.literal_eval(sock.recv(size).decode())

    local_state = folder_state(local)

    all_files = set(local_state) | set(remote_state)

    for f in all_files:
        in_local = f in local_state
        in_remote = f in remote_state

        if in_local and not in_remote:
            send_upload(sock, local, f)

        elif in_remote and not in_local:
            send_delete(sock, f)

        else:
            lt, ls = local_state[f]
            rt, rs = remote_state[f]

            if lt > rt:
                send_upload(sock, local, f)

            elif rt > lt:
                send_delete(sock, f)

    sock.send(struct.pack("!I", 3))
    sock.close()

if __name__ == "__main__":
    main()
