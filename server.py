import socket, os, struct, time

HOST = "0.0.0.0"
PORT = 5001

def recv_all(sock, size):
    data = b""
    while len(data) < size:
        packet = sock.recv(size - len(data))
        if not packet:
            return None
        data += packet
    return data

def send_folder_state(sock, base):
    files = {}
    for root, _, filenames in os.walk(base):
        for name in filenames:
            path = os.path.join(root, name)
            rel = os.path.relpath(path, base)
            stat = os.stat(path)
            files[rel] = (int(stat.st_mtime), stat.st_size)

    data = str(files).encode()
    sock.send(struct.pack("!I", len(data)))
    sock.send(data)

def receive_updates(sock, base):
    while True:
        cmd = struct.unpack("!I", recv_all(sock, 4))[0]

        if cmd == 3:
            break

        name_len = struct.unpack("!I", recv_all(sock, 4))[0]
        filename = recv_all(sock, name_len).decode()

        path = os.path.join(base, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)

        if cmd == 1:
            size = struct.unpack("!Q", recv_all(sock, 8))[0]
            with open(path, "wb") as f:
                remaining = size
                while remaining:
                    chunk = sock.recv(min(4096, remaining))
                    f.write(chunk)
                    remaining -= len(chunk)

        elif cmd == 2:
            if os.path.exists(path):
                os.remove(path)

def main():
    base = input("Folder to sync: ").strip()
    os.makedirs(base, exist_ok=True)

    s = socket.socket()
    s.bind((HOST, PORT))
    s.listen(1)
    print("Server ready...")

    conn, _ = s.accept()
    print("Client connected.")

    send_folder_state(conn, base)

    receive_updates(conn, base)

    conn.close()
    s.close()

if __name__ == "__main__":
    main()
