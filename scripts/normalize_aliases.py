"""Preserve alias records in trash with an audit trail, never discard evidence."""
from sqlalchemy import select
from app.models import Session, Item, Audit, serialize, now
from app.fetch import canonical_url, fingerprint


def main():
    merged=0
    with Session.begin() as db:
        for alias in db.scalars(select(Item).where(Item.deleted_at.is_(None))):
            canonical=canonical_url(alias.url)
            if canonical==alias.url:continue
            key=fingerprint(canonical)
            target=db.scalar(select(Item).where(Item.dedupe_key==key))
            if target is None:
                alias.url,alias.dedupe_key=canonical,key
                db.flush()
                db.add(Audit(actor='migration:canonical-url',action='item.canonicalize',entity_id=alias.id,snapshot=serialize(alias)))
            elif target.id!=alias.id:
                snapshot=serialize(alias)
                alias.deleted_at=now()
                alias.processing_error='来源链接别名，归并至 '+target.id
                db.add(Audit(actor='migration:canonical-url',action='item.merge-alias',entity_id=target.id,
                    snapshot={'canonical_id':target.id,'alias_record':snapshot}))
                merged+=1
    print(f'Canonical aliases merged: {merged}; original records remain recoverable.')


if __name__=='__main__':main()
