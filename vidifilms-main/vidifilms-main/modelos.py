class Filme:
    def __init__(self, titulo, genero, diretor, status="Quero Ver", nota=None, favorito=False, review="", imagem=None, trailer=None):
        # Atributos de instância
        self.titulo = titulo
        self.genero = genero
        self.diretor = diretor
        self.status = status
        self.nota = nota
        self.favorito = favorito
        self.review = review
        self.imagem = imagem
        self.trailer = trailer # Link embutido do YouTube

    def to_dict(self):
        return {
            "titulo": self.titulo,
            "genero": self.genero,
            "diretor": self.diretor,
            "status": self.status,
            "nota": self.nota,
            "favorito": self.favorito,
            "review": self.review,
            "imagem": self.imagem,
            "trailer": self.trailer
        }

class Usuario:
    #ATRIBUTO DE CLASSE: Compartilhado por todas as instâncias de usuários
    PLATAFORMA = "VidiFilms"

    def __init__(self, username, senha, nome_completo, email, genero, data_nascimento, foto_perfil=None, verificado=False, codigo_verificacao=None, filmes_dict=None):
        # Atributos de instância
        self.username = username
        self.senha = senha
        self.nome_completo = nome_completo
        self.email = email
        self.genero = genero
        self.data_nascimento = data_nascimento
        self.foto_perfil = foto_perfil
        self.verificado = verificado
        self.codigo_verificacao = codigo_verificacao
        self.filmes = []
        if filmes_dict:
            for f in filmes_dict:
                self.filmes.append(Filme(**f))

    def to_dict(self):
        return {
            "senha": self.senha,
            "nome_completo": self.nome_completo,
            "email": self.email,
            "genero": self.genero,
            "data_nascimento": self.data_nascimento,
            "foto_perfil": self.foto_perfil,
            "verificado": self.verificado,
            "codigo_verificacao": self.codigo_verificacao,
            "filmes": [f.to_dict() for f in self.filmes]
        }

# 🌟 HERANÇA: A classe Administrador herda características e métodos de Usuario
class Administrador(Usuario):
    def __init__(self, username, senha, nome_completo, email, genero, data_nascimento, foto_perfil=None):
        # O super() invoca o método construtor da classe-pai (Usuario)
        super().__init__(
            username, senha, nome_completo, email, genero, data_nascimento, 
            foto_perfil=foto_perfil, verificado=True, codigo_verificacao=None
        )
        # Atributo de instância exclusivo da classe filha
        self.eh_admin = True