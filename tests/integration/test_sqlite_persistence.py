import pytest

from app.database import DatabaseManager
from app.domain.enums import PatientTier
from app.domain.schemas import DoctorCreate, PatientCreate
from app.repositories.sqlite_repos import SQLiteDoctorRepository, SQLitePatientRepository


@pytest.mark.integration
def test_sqlite_data_persists_across_database_manager_reconnections(tmp_path):
    db_file = str(tmp_path / "clinic_persist.db")

    db1 = DatabaseManager(db_file)
    db1.init_schema()
    p_repo1 = SQLitePatientRepository(db1)
    d_repo1 = SQLiteDoctorRepository(db1)

    p = p_repo1.create(
        PatientCreate(
            full_name="Nusrat Jahan",
            phone="01611998877",
            age=29,
            tier=PatientTier.INSURED,
            email="nusrat@example.com",
        )
    )
    d = d_repo1.create(
        DoctorCreate(
            full_name="Dr. Arif Hossain",
            specialization="Neurology",
            license_code="BMDC-77881",
            consultation_fee=1500.0,
        )
    )

    # Re-open a brand new DatabaseManager pointing to the same SQLite file
    db2 = DatabaseManager(db_file)
    p_repo2 = SQLitePatientRepository(db2)
    d_repo2 = SQLiteDoctorRepository(db2)

    persisted_p = p_repo2.get_by_id(p.id)
    persisted_d = d_repo2.get_by_id(d.id)
    assert persisted_p is not None and persisted_p.full_name == "Nusrat Jahan"
    assert persisted_p.tier == PatientTier.INSURED
    assert persisted_d is not None and persisted_d.license_code == "BMDC-77881"
