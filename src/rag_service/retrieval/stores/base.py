from abc import ABC, abstractmethod


class VectorStore(ABC):
    @abstractmethod
    def add(self, vectors, metadatas):
        pass

    @abstractmethod
    def search(self, vector, k):
        pass

    @abstractmethod
    def persist(self, path):
        pass
