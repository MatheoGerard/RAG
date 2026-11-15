import rag
import rag.indexing as idx

if __name__ == "__main__":
    rag.hello_print("bonjour j existe!")
    print(idx.find_files("data"))
